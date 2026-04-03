from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.config import settings


ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def ensure_upload_directories() -> None:
    settings.ensure_runtime_directories()


async def save_upload_file(upload_file: UploadFile, category: str) -> str:
    ensure_upload_directories()

    if upload_file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image type. Use JPG, PNG, or WEBP.",
        )

    category_dir = settings.upload_dir / category
    category_dir.mkdir(parents=True, exist_ok=True)

    suffix = Path(upload_file.filename or "").suffix.lower() or ALLOWED_IMAGE_TYPES[upload_file.content_type]
    filename = f"{uuid4().hex}{suffix}"
    file_path = category_dir / filename

    contents = await upload_file.read()
    file_path.write_bytes(contents)

    return file_path.relative_to(settings.static_dir).as_posix()


def build_public_asset_url(base_url: str, relative_path: str) -> str:
    return f"{base_url.rstrip('/')}/static/{relative_path.lstrip('/')}"
