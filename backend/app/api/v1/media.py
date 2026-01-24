"""Media upload/download endpoints."""

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, DbSession

router = APIRouter()


@router.post("/upload/audio")
async def upload_audio(
    file: UploadFile = File(...),
    current_user: CurrentUser = None,
    db: DbSession = None,
) -> dict:
    """Upload audio recording."""
    if not file.content_type.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an audio file",
        )

    # TODO: Implement S3 upload
    return {"message": "Audio uploaded successfully", "file_id": "placeholder"}


@router.post("/upload/video")
async def upload_video(
    file: UploadFile = File(...),
    current_user: CurrentUser = None,
    db: DbSession = None,
) -> dict:
    """Upload video recording."""
    if not file.content_type.startswith("video/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a video file",
        )

    # TODO: Implement S3 upload
    return {"message": "Video uploaded successfully", "file_id": "placeholder"}


@router.get("/download/{file_id}")
async def download_file(file_id: str, current_user: CurrentUser) -> StreamingResponse:
    """Download a file by ID."""
    # TODO: Implement S3 download
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Not implemented yet",
    )
