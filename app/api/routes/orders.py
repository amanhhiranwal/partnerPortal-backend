from datetime import UTC, datetime, timedelta
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Notification, Order, OrderItem, Product, Representative, User
from app.schemas.dashboard import RepresentativeOut
from app.schemas.order import OrderCreateIn, OrderItemOut, OrderOut

router = APIRouter(prefix="/orders", tags=["orders"])


def _new_order_no(db: Session) -> str:
    for _ in range(10):
        candidate = f"ORD-{1000 + secrets.randbelow(9000)}"
        if db.scalar(select(Order.id).where(Order.order_no == candidate)) is None:
            return candidate
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not allocate an order number")


def _to_order_out(order: Order, rep: Representative | None) -> OrderOut:
    return OrderOut(
        id=order.id,
        order_no=order.order_no,
        status=order.status,
        note=order.note,
        product_count=order.product_count,
        total_units=order.total_units,
        created_at=order.created_at,
        avp=RepresentativeOut.model_validate(rep) if rep else None,
        items=[OrderItemOut.model_validate(i) for i in order.items],
    )


@router.get("/assigned-avp", response_model=RepresentativeOut | None)
def get_assigned_avp(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.representative_id:
        return None
    rep = db.get(Representative, user.representative_id)
    return RepresentativeOut.model_validate(rep) if rep else None


@router.get("", response_model=list[OrderOut])
def list_orders(
    days: int | None = Query(default=90, ge=1, le=3650),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user.id)
    )
    if days is not None:
        cutoff = datetime.now(UTC) - timedelta(days=days)
        stmt = stmt.where(Order.created_at >= cutoff)
    orders = db.scalars(stmt.order_by(Order.id.desc())).all()
    rep_ids = {o.representative_id for o in orders if o.representative_id}
    reps = {r.id: r for r in db.scalars(select(Representative).where(Representative.id.in_(rep_ids))).all()} if rep_ids else {}
    return [_to_order_out(o, reps.get(o.representative_id)) for o in orders]


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def create_order(body: OrderCreateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Merge identical product + configuration + warranty + addons lines cleanly.
    merged: dict[tuple[str, str, str, tuple[str, ...]], int] = {}
    for entry in body.items:
        config = entry.configuration.strip()
        warranty = entry.warranty.strip()
        addons = tuple(sorted({a.strip() for a in entry.addons if a and a.strip()}))
        key = (entry.slug, config, warranty, addons)
        merged[key] = merged.get(key, 0) + entry.quantity

    slugs = list({k[0] for k in merged})
    products = db.scalars(select(Product).where(Product.slug.in_(slugs))).all()
    by_slug = {p.slug: p for p in products}
    missing = [slug for slug in slugs if slug not in by_slug]
    if missing:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f"Product(s) not found: {', '.join(missing)}",
        )

    rep = db.get(Representative, user.representative_id) if user.representative_id else None
    order_items = [
        OrderItem(
            product_id=by_slug[slug].id,
            sku=by_slug[slug].sku,
            product_name=by_slug[slug].name,
            quantity=qty,
            configuration=config,
            warranty=warranty,
            addons=list(addons),
        )
        for (slug, config, warranty, addons), qty in merged.items()
    ]
    order = Order(
        order_no=_new_order_no(db),
        user_id=user.id,
        representative_id=rep.id if rep else None,
        note=body.note.strip(),
        product_count=len(order_items),
        total_units=sum(i.quantity for i in order_items),
        status="sent_to_avp",
        items=order_items,
    )
    db.add(order)
    db.flush()
    rep_label = rep.name if rep else "your assigned AVP"
    db.add(
        Notification(
            user_id=user.id,
            title=f"Order {order.order_no} sent to your AVP",
            body=f"{order.product_count} {'product' if order.product_count == 1 else 'products'} · {order.total_units} {'unit' if order.total_units == 1 else 'units'} sent to {rep_label} for pricing and availability confirmation.",
            read=False,
        )
    )
    db.commit()
    db.refresh(order)
    return _to_order_out(order, rep)
