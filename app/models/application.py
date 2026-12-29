from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin
from app.models.types import JSONType


class Application(TimestampMixin, Base):
    """A partner registration (the 7-step form). `payload` holds every section except passwords."""

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_no: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="submitted", index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    legal_name: Mapped[str] = mapped_column(String(255))
    gstin: Mapped[str] = mapped_column(String(15), index=True)
    pan: Mapped[str] = mapped_column(String(10), index=True)
    state: Mapped[str] = mapped_column(String(100))
    representative_id: Mapped[int | None] = mapped_column(ForeignKey("representatives.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[dict] = mapped_column(JSONType)
