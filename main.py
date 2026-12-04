from fastapi import FastAPI
from notes.notes_router import router as notes_router
from auth.auth_router import router as auth_router

app = FastAPI(title="Vault API")

app.include_router(notes_router)
app.include_router(auth_router)

@app.get("/health")
async def health():
    return {"status": "ok"}





