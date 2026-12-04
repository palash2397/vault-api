# auth_router.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from auth.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])

# Fake in-memory users table
users = []


class SignupBody(BaseModel):
    email: str
    password: str = Field(min_length=6)
    role: str = "user"  # "user" or "admin"


class LoginBody(BaseModel):
    email: str
    password: str


@router.post("/signup", status_code=201)
async def signup(body: SignupBody):
    for u in users:
        if u["email"] == body.email:
            raise HTTPException(status_code=400, detail="Email already exists")

    user = {
        "id": len(users) + 1,
        "email": body.email,
        "password_hash": hash_password(body.password),
        "role": body.role,
    }
    users.append(user)
    return {"id": user["id"], "email": user["email"], "role": user["role"]}


@router.post("/login")
async def login(body: LoginBody):
    for u in users:
        if u["email"] == body.email and verify_password(body.password, u["password_hash"]):
            token = create_access_token(user_id=u["id"], role=u["role"])
            return {"access_token": token, "token_type": "bearer"}

    raise HTTPException(status_code=401, detail="Invalid email or password")