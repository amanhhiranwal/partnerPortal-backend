import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_db
from app.models import Application, Representative, User
from app.schemas.application import ApplicationIn, ApplicationOut

router = APIRouter(prefix="/applications", tags=["applications"])


def _new_application_no(db: Session) -> str:
    year = datetime.now(UTC).year
    for _ in range(10):
        candidate = f"SG-{year}-{secrets.randbelow(90000) + 10000}"
        if db.scalar(select(Application.id).where(Application.application_no == candidate)) is None:
            return candidate
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not allocate an application number")


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def submit_application(body: ApplicationIn, db: Session = Depends(get_db)):
    problems = body.check_consistency()
    if problems:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "; ".join(problems))

    email = body.account.email.lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")

    rep_id = None
    if body.account.representativeId not in (None, ""):
        rep = db.get(Representative, int(body.account.representativeId))
        rep_id = rep.id if rep else None

    user = User(
        email=email,
        password_hash=hash_password(body.account.password),
        first_name=body.account.firstName,
        last_name=body.account.lastName,
        mobile=body.account.mobile,
        designation=body.account.designation,
        company_name=body.business.legalName,
        partner_type=body.account.partnerType,
        role="partner",
        is_active=False,  # activated when Synergy approves the application
        representative_id=rep_id,
    )
    db.add(user)
    db.flush()

    # Never persist passwords in the application payload.
    payload = body.model_dump()
    payload["account"].pop("password", None)
    payload["account"].pop("confirmPassword", None)

    application = Application(
        application_no=_new_application_no(db),
        status="submitted",
        user_id=user.id,
        legal_name=body.business.legalName,
        gstin=body.business.gstin,
        pan=body.business.pan,
        state=body.business.state,
        representative_id=rep_id,
        payload=payload,
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This application could not be saved (duplicate record)") from None
    return ApplicationOut(application_id=application.application_no, status=application.status)
