# notes_router.py
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from notes.notes_service import NotesService, get_notes_service
from auth.auth import get_current_user, require_admin

router = APIRouter(prefix="/notes", tags=["Notes"])


class NoteCreate(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    content: str = Field(min_length=1)


@router.post("/", status_code=201)
async def create_note(
    body: NoteCreate,
    service: NotesService = Depends(get_notes_service),
    user: dict = Depends(get_current_user),
):
    return await service.create(body.title, body.content, user["user_id"])


@router.get("/")
async def get_notes(service: NotesService = Depends(get_notes_service)):
    return  await service.get_all()


@router.get("/{note_id}")
async def get_one(note_id: int, service: NotesService = Depends(get_notes_service)):
    return await service.get_one(note_id)


@router.delete("/{note_id}")
async def delete_one(
    note_id: int,
    admin: dict = Depends(require_admin),
    service: NotesService = Depends(get_notes_service),
):
    return await service.delete(note_id)
