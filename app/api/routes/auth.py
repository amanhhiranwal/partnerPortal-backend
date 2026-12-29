import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_google_registration_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import Application, User
from app.schemas.auth import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    GooglePendingOut,
    GoogleRegisterOut,
    LoginRequest,
    MessageOut,
    TokenOut,
    UserOut,
)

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
    # Always return a generic message to avoid leaking whether an email exists.
    # Wire SMTP / email provider here to send real reset links in production.
    _ = db.scalar(select(User.id).where(User.email == body.email.lower()))
    return MessageOut(
        message="If an account exists for that email, we have sent password reset instructions."
    )
