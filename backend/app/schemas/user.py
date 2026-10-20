from pydantic import BaseModel, EmailStr
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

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
    age: int | None = None
    height: float | None = None
    activity_level: str | None = None
    goal: str | None = None
    diet_preference: str | None = None
    training_days: int | None = 3
    allergens: str | None = None
    disliked_foods: str | None = None
    favorite_foods: str | None = None
    meals_count: int | None = 3
    meals_distribution: str | None = None

class UserProfileUpdate(UserProfileBase):
    weight: float | None = None  # To update BodyStat at the same time

class UserProfileResponse(UserProfileBase):
    id: str
    user_id: str
    weight: float | None = None

    class Config:
        from_attributes = True
