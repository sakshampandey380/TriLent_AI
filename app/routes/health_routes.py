from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.dependencies import get_current_user
from app.models.schemas.health_schema import HealthChatHistoryItem, HealthChatResponse, HealthProfileRequest, HealthProfileResponse
from app.services.health_service import HealthService
from app.storage.upload import save_upload_file


router = APIRouter(prefix="/health", tags=["Health"])
service = HealthService()


@router.post("/profile", response_model=HealthProfileResponse)
def upsert_health_profile(
    payload: HealthProfileRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HealthProfileResponse:
    return service.upsert_profile(db, current_user.id, payload)


@router.get("/profile", response_model=HealthProfileResponse)
def get_health_profile(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> HealthProfileResponse:
    return service.get_profile(db, current_user.id)


@router.post("/chat", response_model=HealthChatResponse)
async def chat_health_assistant(
    message: str = Form(...),
    image: UploadFile | None = File(default=None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HealthChatResponse:
    image_relative_path = None
    if image is not None:
        image_relative_path = await save_upload_file(image, "health")
    return await service.chat(db, user=current_user, message=message, image_relative_path=image_relative_path)


@router.get("/chat/history", response_model=list[HealthChatHistoryItem])
def health_history(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[HealthChatHistoryItem]:
    return service.list_history(db, current_user.id)
