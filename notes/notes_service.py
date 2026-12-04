# notes_service.py
from fastapi import HTTPException


class NotesService:
    def __init__(self):
        self.notes = []
        self.next_id = 1

    def create(self, title: str, content: str):
        note = {"id": self.next_id, "title": title, "content": content}
        self.next_id += 1
        self.notes.append(note)
        return note

    def get_all(self):
        return self.notes

    def get_one(self, note_id: int):
        for note in self.notes:
            if note["id"] == note_id:
                return note
        raise HTTPException(status_code=404, detail="Note not found")

    def delete(self, note_id: int):
        note = self.get_one(note_id)  # reuses get_one's 404 check!
        self.notes.remove(note)
        return {"detail": "Note deleted successfully"}


# One shared instance (like a NestJS singleton provider)
notes_service = NotesService()


def get_notes_service() -> NotesService:
    return notes_service