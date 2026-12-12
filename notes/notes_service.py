from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.database import get_db
from notes.notes_model import Note
from ai.ai_service import AIService

  
class NotesService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, title: str, content: str, user_id: int):
        embedding = await AIService().get_embedding(f"{title}: {content}")
        note = Note(
            title=title,
            content=content,
            user_id=user_id,
            embedding=embedding,
        )
        self.db.add(note)
        await self.db.commit()
        await self.db.refresh(note)
        return note

    async def get_all(self):
        result = await self.db.execute(select(Note))
        return result.scalars().all()

    async def get_one(self, note_id: int):
        result = await self.db.execute(select(Note).where(Note.id == note_id))
        note = result.scalar_one_or_none()
        if not note:
            raise HTTPException(status_code=404, detail="Note not found")
        return note

    async def delete(self, note_id: int):

        note = await self.get_one(note_id)
        await self.db.delete(note)
        await self.db.commit()
        return {"detail": "Note deleted successfully"}

    async def get_all_for_user(self, user_id: int):
        result = await self.db.execute(select(Note).where(Note.user_id == user_id))
        return list(result.scalars().all())

# One shared instance (like a NestJS singleton provider)
def get_notes_service(db: AsyncSession = Depends(get_db)) -> NotesService:
    return NotesService(db)
