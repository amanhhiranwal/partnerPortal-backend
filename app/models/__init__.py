# Import every model here so Alembic autogenerate can discover them.
from app.db.base import Base  # noqa: F401
from app.models.application import Application  # noqa: F401
from app.models.catalog import (  # noqa: F401
    BlogPost,
    HeroSlide,
    NewsItem,
    Notification,
    Product,
    Representative,
    SpecSheet,
)
from app.models.order import Order, OrderItem  # noqa: F401
from app.models.user import PasswordResetToken, User  # noqa: F401
