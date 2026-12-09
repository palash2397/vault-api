# notes/note_model.py
from sqlalchemy import JSON,ForeignKey,String, Text
from sqlalchemy.orm import Mapped, mapped_column
from db.database import Base


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    content: Mapped[str] = mapped_column(Text)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)