from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    # bcrypt solo usa los primeros 72 bytes
    password: str = Field(min_length=8, max_length=72)

class UserResponse(UserBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: str | None = None

class UserProfileBase(BaseModel):
    gender: str | None = None
    age: int | None = Field(default=None, ge=10, le=100)
    height: float | None = Field(default=None, gt=100, lt=250)  # cm
    activity_level: str | None = None
    goal: str | None = None
    diet_preference: str | None = None
    training_days: int | None = Field(default=3, ge=1, le=7)

class UserProfileUpdate(UserProfileBase):
    weight: float | None = Field(default=None, gt=20, lt=400)  # To update BodyStat at the same time

class UserProfileResponse(UserProfileBase):
    id: str
    user_id: str
    weight: float | None = None

    class Config:
        from_attributes = True
