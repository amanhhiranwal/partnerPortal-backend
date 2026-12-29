from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import BlogPost, NewsItem, Notification, Product, SpecSheet, User
from app.schemas.auth import MessageOut
from app.schemas.dashboard import (
    BlogOut,
    NewsOut,
    NotificationListOut,
    NotificationOut,
    ProductOut,
    SpecGroupOut,
    SpecSheetOut,
)

router = APIRouter(tags=["content"])


@router.get("/products", response_model=list[ProductOut])
def list_products(
    company: str | None = None,
    category: str | None = None,
    is_new: bool | None = None,
    q: str | None = Query(default=None, max_length=100),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Product)
    if company:
        stmt = stmt.where(Product.company == company)
    if category:
        stmt = stmt.where(Product.category == category)
    if is_new is not None:
        stmt = stmt.where(Product.is_new.is_(is_new))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(Product.name.ilike(pattern) | Product.tagline.ilike(pattern))
    return db.scalars(stmt.order_by(Product.id)).all()


@router.get("/products/{slug}", response_model=ProductOut)
def get_product(slug: str, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    product = db.scalar(select(Product).where(Product.slug == slug))
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Product not found")
    return product


@router.get("/news", response_model=list[NewsOut])
def list_news(_: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(NewsItem).order_by(NewsItem.sort_order, NewsItem.id)).all()


@router.get("/blogs", response_model=list[BlogOut])
def list_blogs(
    category: str | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(BlogPost)
    if category:
        stmt = stmt.where(BlogPost.category == category)
    blogs = db.scalars(stmt.order_by(BlogPost.published.desc(), BlogPost.id.desc())).all()
    return [
        BlogOut(
            id=b.id,
            category=b.category,
            title=b.title,
            excerpt=b.excerpt,
            published=f"{b.published.day:02d} {b.published.strftime('%b %Y')}",
            read_minutes=b.read_minutes,
            image=b.image,
        )
        for b in blogs
    ]


@router.get("/spec-sheets", response_model=list[SpecGroupOut])
def list_spec_sheets(
    company: str | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(SpecSheet)
    if company:
        stmt = stmt.where(SpecSheet.company == company)
    sheets = db.scalars(stmt.order_by(SpecSheet.sort_order, SpecSheet.id)).all()
    groups: dict[str, list[SpecSheetOut]] = {}
    for s in sheets:
        groups.setdefault(s.company, []).append(SpecSheetOut.model_validate(s))
    return [SpecGroupOut(company=c, items=items) for c, items in groups.items()]


@router.get("/notifications", response_model=NotificationListOut)
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.scalars(
        select(Notification)
        .where((Notification.user_id == user.id) | (Notification.user_id.is_(None)))
        .order_by(Notification.id.desc())
    ).all()
    unread_count = sum(1 for n in items if not n.read)
    return NotificationListOut(
        items=[NotificationOut.model_validate(n) for n in items],
        unread_count=unread_count,
    )


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            (Notification.user_id == user.id) | (Notification.user_id.is_(None)),
        )
    )
    if notif is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    notif.read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/notifications/read-all", response_model=MessageOut)
def mark_all_notifications_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(
        update(Notification)
        .where(
            ((Notification.user_id == user.id) | (Notification.user_id.is_(None))),
            Notification.read.is_(False),
        )
        .values(read=True)
    )
    db.commit()
    return MessageOut(message="All notifications marked as read.")
