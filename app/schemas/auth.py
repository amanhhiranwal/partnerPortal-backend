from pydantic import BaseModel, ConfigDict, EmailStr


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
