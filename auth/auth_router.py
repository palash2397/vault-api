# auth_router.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from auth.auth import hash_password, verify_password, create_access_token
from auth.user_model import User
from db.database import get_db
from auth.user_service import UserService, get_user_service
from auth.auth_schema import SignupBody, LoginBody

router = APIRouter(prefix="/auth", tags=["Auth"])



@router.post("/signup", status_code=201)
async def signup(
        body: SignupBody,   
        service: UserService = Depends(get_user_service),
     
         ):
        return await service.signup(body)

@router.post("/login", status_code=201)
async def login(
        body: LoginBody,   
        service: UserService = Depends(get_user_service),
     
         ):
        return await service.login(body)


        


