# ai/ai_service.py
from fastapi import HTTPException
from openai import AsyncOpenAI
from ai.ai_schema import NoteSummary
from config.config import settings
from notes.notes_model import Note
from ai.ai_schema import AskNotesResponse, AgentResponse
import math
from ai.ai_schema import NoteMatch
import json


class AIService:
    def __init__(self):
        if not settings.openai_api_key:
            raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not set in .env")
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def summarize(self, text: str) -> NoteSummary:
        response = await self.client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Summarize the user's note and extract 2-4 short tags.",
                },
                {"role": "user", "content": text},
            ],
            response_format=NoteSummary,
        )
        return response.choices[0].message.parsed

    async def ask_stream(self, question: str):
        stream = await self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful backend engineering assistant."},
                {"role": "user", "content": question},
            ],
            stream=True,  # <-- tells OpenAI to send words as they are generated
        )

        async for chunk in stream:
            text = chunk.choices[0].delta.content
            if text:
                yield text

    async def ask_notes(self, question: str, notes: list[Note]) -> AskNotesResponse:
        if not notes:
            return AskNotesResponse(
                answer="You don't have any saved notes yet.",
                source_note_ids=[],
            )
        top_matches = await self.search_notes(question, notes, top_k=2)
        top_ids = {m.note_id for m in top_matches}
        relevant_notes = [n for n in notes if n.id in top_ids]
        context = "\n\n".join(
          f"[Note #{n.id}] {n.title}: {n.content}" for n in relevant_notes
        )

        response = await self.client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer the user's question using ONLY the notes provided below. "
                        "If the answer is not in the notes, say 'I could not find that in your notes.' "
                        "List the IDs of the notes you used in source_note_ids.\n\n"
                        f"USER NOTES:\n{context}"
                    ),
                },
                {"role": "user", "content": question},
            ],
            response_format=AskNotesResponse,
        )
        return response.choices[0].message.parsed
    
    async def get_embedding(self, text: str) -> list[float]:
        res = await self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text,
        )
        return res.data[0].embedding

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(y * y for y in b))
        return dot / (mag_a * mag_b)

    async def search_notes(self, query: str, notes: list[Note], top_k: int = 2) -> list[NoteMatch]:
        
        if not notes:
            return []

        # 1. Turn the user's question into numbers
        query_vec = await self.get_embedding(query)

        # 2. Compare against each note and score it
        scored = []
        for note in notes:
            note_vec = note.embedding or await self.get_embedding(f"{note.title}: {note.content}")
            score = self.cosine_similarity(query_vec, note_vec)
            scored.append(NoteMatch(note_id=note.id, title=note.title, score=round(score, 3)))

        # 3. Sort highest score first and return top_k
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]
        
    async def run_agent(self, message: str, user_id: int, notes_service) -> AgentResponse:
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "create_note",
                    "description": "Save a new note in the user's database.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Short note title (3-100 chars)"},
                            "content": {"type": "string", "description": "Full note content"},
                        },
                        "required": ["title", "content"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "search_notes",
                    "description": "Search the user's saved notes by meaning and return matching note IDs, titles, and content.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "What to search for"},
                        },
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "delete_note",
                    "description": "Delete one of the user's notes by its ID.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "note_id": {"type": "integer", "description": "The ID of the note to delete"},
                        },
                        "required": ["note_id"],
                    },
                },
            },
        ]

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful notes assistant. You can create, search, and delete the user's notes. "
                    "Always search first before deleting if you don't know the note_id."
                ),
            },
            {"role": "user", "content": message},
        ]

        actions_taken = []

        # Max 5 rounds (safety limit so it can never loop forever)
        for _ in range(5):
            res = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=tools,
            )
            ai_msg = res.choices[0].message

            # No tool requested -> AI is done, return its final reply!
            if not ai_msg.tool_calls:
                return AgentResponse(
                    reply=ai_msg.content or "",
                    actions_taken=actions_taken,
                )

            messages.append(ai_msg)

            # Execute every tool the AI asked for in this round
            for tool_call in ai_msg.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)
                actions_taken.append(name)

                if name == "create_note":
                    note = await notes_service.create(args["title"], args["content"], user_id)
                    tool_result = f"Saved note id={note.id}, title='{note.title}'"

                elif name == "search_notes":
                    user_notes = await notes_service.get_all_for_user(user_id)
                    matches = await self.search_notes(args["query"], user_notes, top_k=3)
                    matched_ids = {m.note_id for m in matches}
                    details = [
                        f"id={n.id}, title='{n.title}', content='{n.content}'"
                        for n in user_notes
                        if n.id in matched_ids
                    ]
                    tool_result = "\n".join(details) if details else "No matching notes found."

                elif name == "delete_note":
                    note = await notes_service.get_one(args["note_id"])
                    # Security check: never let a user delete someone else's note!
                    if note.user_id != user_id:
                        tool_result = "Permission denied: that note belongs to another user."
                    else:
                        await notes_service.delete(note.id)
                        tool_result = f"Deleted note id={note.id}, title='{note.title}'"

                else:
                    tool_result = f"Unknown tool: {name}"

                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                })

        return AgentResponse(
            reply="Stopped after reaching the maximum number of steps.",
            actions_taken=actions_taken,
        )
def get_ai_service() -> AIService:
    return AIService()


