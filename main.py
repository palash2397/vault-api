from contextlib import asynccontextmanager
from db.database import Base, engine
from notes.notes_model import Note
from auth.user_model import User


from fastapi import FastAPI
from notes.notes_router import router as notes_router
from auth.auth_router import router as auth_router
from files.files_router import router as file_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Runs once when the server shuts down
    await engine.dispose()


app = FastAPI(title="Vault API", lifespan=lifespan)

app.include_router(notes_router)
app.include_router(auth_router)
app.include_router(file_router)



@app.get("/health")
async def health():
    return {"status": "ok"}



# uv run fastapi dev main.py    
