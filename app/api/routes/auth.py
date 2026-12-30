import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.email import send_password_reset_email
from app.core.security import (
    create_access_token,
    create_google_registration_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.db.session import get_db
from app.models import Application, PasswordResetToken, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GooglePendingOut,
    GoogleRegisterOut,
    LoginRequest,
    MessageOut,
    ResetPasswordRequest,
    TokenOut,
    UserOut,
)

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/auth", tags=["auth"])

PENDING_REVIEW_MSG = (
    "Your partner application is still under review. We’ll email you once it is approved."
)
REJECTED_MSG = "Your partner application was rejected. Please contact Synergy support for details."


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if not user.is_active:
        latest_app = db.scalar(
            select(Application).where(Application.user_id == user.id).order_by(Application.id.desc())
        )
        if latest_app and latest_app.status == "rejected":
            raise HTTPException(status.HTTP_403_FORBIDDEN, REJECTED_MSG)
        raise HTTPException(status.HTTP_403_FORBIDDEN, PENDING_REVIEW_MSG)
    return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))


@router.post("/google", response_model=TokenOut | GoogleRegisterOut | GooglePendingOut)
def google_auth(body: GoogleAuthRequest, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Google Sign-In is not configured on the server yet (missing GOOGLE_CLIENT_ID).",
        )

    try:
        info = google_id_token.verify_oauth2_token(
            body.credential,
            google_requests.Request(),
            settings.google_client_id,
        )
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid Google sign-in token") from None

    email = (info.get("email") or "").strip().lower()
    sub = (info.get("sub") or "").strip()
    if not email or not sub or not info.get("email_verified"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Google account email is not verified")

    user = db.scalar(select(User).where((User.google_sub == sub) | (User.email == email)))
    if user is not None:
        if user.google_sub is None:
            user.google_sub = sub
            db.commit()
            db.refresh(user)

        if user.is_active:
            return TokenOut(access_token=create_access_token(user.id), user=UserOut.model_validate(user))

        latest_app = db.scalar(
            select(Application).where(Application.user_id == user.id).order_by(Application.id.desc())
        )
        # If the user signed up with Google but hasn't submitted the registration form yet, send them to /register.
        if latest_app is None and user.auth_provider == "google":
            reg = GoogleRegisterOut(
                status="needs_registration",
                message="Complete your partner registration so Synergy Admin can review and activate your account.",
                registration_token=create_google_registration_token(user.id, user.email),
                user=UserOut.model_validate(user),
            )
            return JSONResponse(status_code=status.HTTP_202_ACCEPTED, content=reg.model_dump())

        if latest_app and latest_app.status == "rejected":
            raise HTTPException(status.HTTP_403_FORBIDDEN, REJECTED_MSG)
        raise HTTPException(status.HTTP_403_FORBIDDEN, PENDING_REVIEW_MSG)

    # Create a pending partner account for brand-new Google sign-ups and send them to /register.
    first_name = (info.get("given_name") or email.split("@")[0]).strip()[:100]
    last_name = (info.get("family_name") or "").strip()[:100]
    new_user = User(
        email=email,
        password_hash=hash_password(secrets.token_urlsafe(32)),
        first_name=first_name,
        last_name=last_name,
        role="partner",
        auth_provider="google",
        google_sub=sub,
        is_active=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    reg = GoogleRegisterOut(
        status="needs_registration",
        message="Google account connected! Complete your partner registration so Synergy Admin can review and approve your account.",
        registration_token=create_google_registration_token(new_user.id, new_user.email),
        user=UserOut.model_validate(new_user),
    )
    return JSONResponse(status_code=status.HTTP_202_ACCEPTED, content=reg.model_dump())


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/forgot-password", response_model=MessageOut)
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    generic = MessageOut(
        message="If an account exists for that email, we have sent password reset instructions."
    )
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None:
        return generic

    now = datetime.now(UTC)
    # Invalidate any older unused reset tokens for this user.
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    raw_token, token_hash = generate_reset_token()
    expires_at = now + timedelta(minutes=settings.reset_token_minutes)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
    )
    db.commit()

    reset_url = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
    try:
        send_password_reset_email(user.email, reset_url, settings.reset_token_minutes)
    except Exception as exc:
        logger.warning("Failed to send password reset email to %s: %s", user.email, exc)

    return generic


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    if body.new_password != body.confirm_password:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Passwords do not match")

    token_hash = hash_reset_token(body.token.strip())
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    now = datetime.now(UTC)
    expires_at = record.expires_at if record else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)

    if record is None or record.used_at is not None or expires_at is None or expires_at <= now:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired password reset link")

    user = db.get(User, record.user_id)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired password reset link")

    user.password_hash = hash_password(body.new_password)
    # Mark this token (and any other unused tokens for the user) as used.
    db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    db.commit()
    return MessageOut(message="Your password has been reset successfully.")
