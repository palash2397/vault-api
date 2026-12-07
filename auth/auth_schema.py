# auth/auth_schema.py
from pydantic import BaseModel, Field


class SignupBody(BaseModel):
    email: str
    password: str = Field(min_length=6)
    role: str = "user"


class LoginBody(BaseModel):
    email: str
    password: str