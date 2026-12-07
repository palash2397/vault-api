from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.database import get_db
from auth.user_model import User
from sqlalchemy.ext.asyncio import AsyncSession
from auth.auth import hash_password, verify_password, create_access_token
from pydantic import BaseModel, Field

from auth.auth_schema import SignupBody, LoginBody




class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def signup(self, body: SignupBody, db: AsyncSession = Depends(get_db)):
        result = await self.db.execute(select(User).where(User.email == body.email))
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email already exis  ts")

        user = User(
             email=body.email,
             password_hash=hash_password(body.password),
             role=body.role,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return {"id": user.id, "email": user.email, "role": user.role}
   
    async def login(self,body: LoginBody, db: AsyncSession = Depends(get_db)):
      result = await self.db.execute(select(User).where(User.email == body.email))
      user = result.scalar_one_or_none()

      if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

      token = create_access_token(user_id=user.id, role=user.role)
      return {"access_token": token, "token_type": "bearer"}
 

def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(db)
