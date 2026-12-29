from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import Application, Notification, User
from app.schemas.admin import (
    AdminApplicationDetailOut,
    AdminApplicationSummaryOut,
    AdminReviewRequest,
    AdminUserOut,
    AdminUserStatusRequest,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def _to_summary(app: Application, user: User | None) -> AdminApplicationSummaryOut:
    return AdminApplicationSummaryOut(
        id=app.id,
        application_no=app.application_no,
        status=app.status,
        legal_name=app.legal_name,
        gstin=app.gstin,
        pan=app.pan,
        state=app.state,
        representative_id=app.representative_id,
        user_id=app.user_id,
        user_email=user.email if user else None,
        user_name=f"{user.first_name} {user.last_name}".strip() if user else None,
        user_is_active=user.is_active if user else None,
        auth_provider=user.auth_provider if user else None,
        created_at=app.created_at,
        updated_at=app.updated_at,
        reviewed_at=app.reviewed_at,
        reviewed_by=app.reviewed_by,
        review_note=app.review_note,
    )


@router.get("/applications", response_model=list[AdminApplicationSummaryOut])
def list_applications(
    status_filter: str | None = Query(default="submitted", alias="status"),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(Application, User).outerjoin(User, Application.user_id == User.id)
    if status_filter and status_filter.lower() != "all":
        stmt = stmt.where(Application.status == status_filter.lower())
    rows = db.execute(stmt.order_by(Application.created_at.desc(), Application.id.desc())).all()
    return [_to_summary(app, user) for app, user in rows]


@router.get("/applications/{application_id}", response_model=AdminApplicationDetailOut)
def get_application_detail(
    application_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if app is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    user = db.get(User, app.user_id) if app.user_id else None
    summary = _to_summary(app, user)
    return AdminApplicationDetailOut(**summary.model_dump(), payload=app.payload or {})


@router.patch("/applications/{application_id}/approve", response_model=AdminApplicationSummaryOut)
def approve_application(
    application_id: int,
    body: AdminReviewRequest | None = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if app is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    if app.status == "approved":
        user = db.get(User, app.user_id) if app.user_id else None
        return _to_summary(app, user)

    app.status = "approved"
    app.reviewed_at = datetime.now(UTC)
    app.reviewed_by = admin.id
    app.review_note = body.note if body else None

    user = db.get(User, app.user_id) if app.user_id else None
    if user is not None:
        user.is_active = True
        db.add(
            Notification(
                user_id=user.id,
                title="Your partner application is approved",
                body="You can now sign in to access partner pricing, orders, and spec sheets.",
            )
        )

    db.commit()
    db.refresh(app)
    if user is not None:
        db.refresh(user)
    return _to_summary(app, user)


@router.patch("/applications/{application_id}/reject", response_model=AdminApplicationSummaryOut)
def reject_application(
    application_id: int,
    body: AdminReviewRequest | None = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    app = db.get(Application, application_id)
    if app is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")

    app.status = "rejected"
    app.reviewed_at = datetime.now(UTC)
    app.reviewed_by = admin.id
    app.review_note = body.note if body else None

    user = db.get(User, app.user_id) if app.user_id else None
    if user is not None:
        user.is_active = False

    db.commit()
    db.refresh(app)
    if user is not None:
        db.refresh(user)
    return _to_summary(app, user)


@router.get("/users", response_model=list[AdminUserOut])
def list_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.patch("/users/{user_id}/status", response_model=AdminUserOut)
def set_user_status(
    user_id: int,
    body: AdminUserStatusRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin.id and not body.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own admin account")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    return user
