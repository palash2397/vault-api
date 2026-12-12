from pydantic import BaseModel, Field


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=10)

class NoteSummary(BaseModel):
    summary: str
    tags: list[str]
    is_urgent: bool

class AskNotesResponse(BaseModel):
    answer: str
    source_note_ids: list[int]

class AskRequest(BaseModel):
    question: str = Field(min_length=3)

class NoteMatch(BaseModel):
    note_id: int
    title: str
    score: float

class AgentResponse(BaseModel):
    reply: str
    actions_taken: list[str] = []