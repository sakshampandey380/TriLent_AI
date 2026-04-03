from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    country: str | None = Field(default=None, max_length=100)
    age: int | None = Field(default=None, ge=0, le=120)
    height: float | None = Field(default=None, gt=0)
    weight: float | None = Field(default=None, gt=0)


class UserLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    country: str | None = None
    age: int | None = None
    height: float | None = None
    weight: float | None = None
    profile_image: str | None = None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
