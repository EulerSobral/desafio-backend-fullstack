"""
Authentication Schemas
=======================
Pydantic v2 models for authentication.

You should implement here:
- RegisterRequest: email (EmailStr), full_name (str), password (str, min length 8)
- LoginRequest: email (EmailStr), password (str)   (if you use a JSON login)
- TokenResponse: access_token (str), token_type (str = "bearer")
- UserResponse: id (UUID), email, full_name, created_at
  (use `model_config = ConfigDict(from_attributes=True)` to build it from
  the SQLAlchemy model)
""" 
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field 

class RegisterRequest(BaseModel):
    email: EmailStr = Field(..., description="The user's email address")
    password: str = Field(..., min_length=8, description="The user's password")
    full_name: str = Field(..., description="The user's full name")

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    full_name: str
    created_at: datetime


class LoginRequest(BaseModel): 
    email: EmailStr 
    password: str 

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"