# files/files_router.py
import time
from fastapi import APIRouter, BackgroundTasks, Depends, UploadFile
from auth.auth import get_current_user

router = APIRouter(prefix="/files", tags=["Files"])


def process_file_in_background(filename: str, size: int):
    # Pretend this is slow work (e.g. parsing PDF or generating embeddings)
    time.sleep(3)
    print(f"✅ Finished processing {filename} ({size} bytes)")


@router.post("/upload", status_code=202)
async def upload_file(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    user: dict = Depends(get_current_user),
):
    content = await file.read()

    # Schedule slow work to run AFTER we send the response
    background_tasks.add_task(process_file_in_background, file.filename, len(content))

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(content),
        "status": "uploaded — processing in background",
    }