# auth-service/app/models.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"

class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: str
    
class UserCreate(UserBase):
    password: str
    role: UserRole = UserRole.USER

class UserDB(UserBase):
    id: str = Field(...)
    password: str
    isVerified: bool = False
    role: UserRole
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        orm_mode = True

class UserOut(UserBase):
    id: str
    isVerified: bool
    role: UserRole
    created_at: datetime
    
    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

class Permission(BaseModel):
    action: str
    resource: str
    
class PermissionCheck(BaseModel):
    user_id: str
    action: str
    resource: str