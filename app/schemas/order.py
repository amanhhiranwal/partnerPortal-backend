from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.dashboard import RepresentativeOut


class OrderItemIn(BaseModel):
    slug: str = Field(min_length=1, max_length=120)
    quantity: int = Field(ge=1, le=9999)


class OrderCreateIn(BaseModel):
    items: list[OrderItemIn] = Field(min_length=1)
    note: str = Field(default="", max_length=2000)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    sku: str
    product_name: str
    quantity: int


class OrderOut(BaseModel):
    id: int
    order_no: str
    status: str
    note: str
    product_count: int
    total_units: int
    created_at: datetime
    avp: RepresentativeOut | None = None
    items: list[OrderItemOut]
