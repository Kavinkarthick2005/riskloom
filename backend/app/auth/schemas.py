from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, EmailStr
from app.db.models import UserRole

class UserProfile(BaseModel):
    """Schema for returning full user profile details."""
    user_id: UUID
    firebase_uid: str
    username: Optional[str]
    email: EmailStr
    role: UserRole
    base_currency: str
    email_alerts: bool
    created_at: datetime

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    """Schema for updating user profile settings."""
    username: Optional[str] = None
    base_currency: Optional[str] = None
    email_alerts: Optional[bool] = None

class SyncResponse(BaseModel):
    """Schema for the /sync endpoint response."""
    user_id: UUID
    username: Optional[str]
    email: EmailStr
    role: UserRole
    is_new_user: bool
