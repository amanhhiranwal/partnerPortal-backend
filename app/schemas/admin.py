from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class AdminReviewRequest(BaseModel):
    note: str | None = None


class AdminUserStatusRequest(BaseModel):
    is_active: bool


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    first_name: str
    last_name: str
    mobile: str | None = None
    designation: str | None = None
    company_name: str | None = None
    partner_type: str | None = None
    role: str
    auth_provider: str
    is_active: bool
    representative_id: int | None = None


class AdminApplicationSummaryOut(BaseModel):
    id: int
    application_no: str
    status: str
    legal_name: str
    gstin: str
    pan: str
    state: str
    representative_id: int | None = None
    user_id: int | None = None
    user_email: str | None = None
    user_name: str | None = None
    user_is_active: bool | None = None
    auth_provider: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    reviewed_at: datetime | None = None
    reviewed_by: int | None = None
    review_note: str | None = None


class AdminApplicationDetailOut(AdminApplicationSummaryOut):
    payload: dict
