from datetime import date

from pydantic import BaseModel, ConfigDict


class _ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class NotificationOut(_ORM):
    id: int
    title: str
    body: str
    read: bool


class NewsOut(_ORM):
    id: int
    theme: str
    eyebrow: str
    title: str
    body: str
    cta: str
    cta_to: str
    image: str | None = None


class ProductOut(_ORM):
    id: int
    slug: str
    name: str
    company: str
    category: str
    tagline: str
    image: str | None = None
    is_new: bool


class BlogOut(_ORM):
    id: int
    category: str
    title: str
    excerpt: str
    published: str
    read_minutes: int
    image: str | None = None


class SpecSheetOut(_ORM):
    id: int
    title: str
    size_mb: float


class SpecGroupOut(BaseModel):
    company: str
    items: list[SpecSheetOut]


class RepresentativeOut(_ORM):
    id: int
    code: str
    name: str
    role: str
    territory: str


class DashboardOut(BaseModel):
    notifications: list[NotificationOut]
    news: list[NewsOut]
    new_arrivals: list[ProductOut]
    blogs: list[BlogOut]
    spec_sheets: list[SpecGroupOut]


class NotificationListOut(BaseModel):
    items: list[NotificationOut]
    unread_count: int


__all__ = ["date"]
