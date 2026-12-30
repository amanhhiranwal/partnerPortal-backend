from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    first_name: str
    last_name: str
    company_name: str | None = None
    partner_type: str | None = None
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=1)


class MessageOut(BaseModel):
    message: str


class GoogleAuthRequest(BaseModel):
    credential: str


class GooglePendingOut(BaseModel):
    status: str = "pending_approval"
    message: str
    user: UserOut


class GoogleRegisterOut(BaseModel):
    status: str = "needs_registration"
    message: str
    registration_token: str
    user: UserOut
