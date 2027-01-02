from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.types import JSONType


class Order(Base):
    """A partner order request sent to the partner's assigned AVP/representative."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_no: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    representative_id: Mapped[int | None] = mapped_column(ForeignKey("representatives.id"), nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    product_count: Mapped[int] = mapped_column(Integer)
    total_units: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), default="sent_to_avp", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderItem.id",
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    sku: Mapped[str] = mapped_column(String(40), default="")
    product_name: Mapped[str] = mapped_column(String(200))
    quantity: Mapped[int] = mapped_column(Integer)
    configuration: Mapped[str] = mapped_column(String(120), default="")
    warranty: Mapped[str] = mapped_column(String(40), default="")
    addons: Mapped[list] = mapped_column(JSONType, default=list)

    order: Mapped[Order] = relationship(back_populates="items")
