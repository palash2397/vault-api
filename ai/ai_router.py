# ai/ai_router.py
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from ai.ai_schema import NoteSummary, SummarizeRequest, AskRequest, AskNotesResponse, AgentResponse
from ai.ai_service import AIService, get_ai_service
from auth.auth import get_current_user

from ai.ai_schema import NoteMatch
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from db.database import get_db
from notes.notes_model import Note
from notes.notes_service import NotesService, get_notes_service

router = APIRouter(prefix="/ai", tags=["AI"])



@router.post("/summarize", response_model=NoteSummary)
async def summarize_text(
    body: SummarizeRequest,
    service: AIService = Depends(get_ai_service),
    user: dict = Depends(get_current_user),
):
    return await service.summarize(body.text)

@router.post("/ask-stream")
async def ask_stream(
    body: AskRequest,
    service: AIService = Depends(get_ai_service),
    user: dict = Depends(get_current_user),
):
   return StreamingResponse(
        service.ask_stream(body.question),
        media_type="text/plain",
    )

@router.post("/ask-notes", response_model=AskNotesResponse)
async def ask_notes(
    body: AskRequest,
    db: AsyncSession = Depends(get_db),
    service: AIService = Depends(get_ai_service),
    user: dict = Depends(get_current_user),
):
    result = await db.execute(select(Note).where(Note.user_id == user["user_id"]))
    user_notes = list(result.scalars().all())

    return await service.ask_notes(body.question, user_notes)

@router.post("/search-notes", response_model=list[NoteMatch])
async def search_notes(
    body: AskRequest,
    db: AsyncSession = Depends(get_db),
    service: AIService = Depends(get_ai_service),
    user: dict = Depends(get_current_user),
):
    result = await db.execute(select(Note).where(Note.user_id == user["user_id"]))
    user_notes = list(result.scalars().all())
    return await service.search_notes(body.question, user_notes)


@router.post("/agent", response_model=AgentResponse)
async def run_agent(
    body: AskRequest,
    ai_service: AIService = Depends(get_ai_service),
    notes_service: NotesService = Depends(get_notes_service),
    user: dict = Depends(get_current_user),
):
    return await ai_service.run_agent(body.question, user["user_id"], notes_service)