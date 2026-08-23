"""Authentication and authorization models."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, EmailStr


class UserRole(str, Enum):
    """User roles."""
    USER = "user"
    ADMIN = "admin"


@dataclass
class User:
    """User model."""
    id: str
    email: str
    hashed_password: str
    role: UserRole = UserRole.USER
    full_name: Optional[str] = None
    is_active: bool = True
    created_at: datetime = None
    last_login: Optional[datetime] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()


class TokenData(BaseModel):
    """JWT token data."""
    sub: str  # user id
    email: str
    role: UserRole
    exp: datetime


class UserCreate(BaseModel):
    """User creation request."""
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    """User response model."""
    id: str
    email: str
    full_name: Optional[str] = None
    role: UserRole
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    """Token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginRequest(BaseModel):
    """Login request."""
    email: EmailStr
    password: str