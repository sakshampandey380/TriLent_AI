from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.dependencies import get_current_user
from app.models.schemas.house_schema import HousePredictionResponse, HousePredictionResult
from app.services.house_service import HousePredictionService
from app.storage.upload import save_upload_file


router = APIRouter(prefix="/house", tags=["House Prediction"])
service = HousePredictionService()


@router.post("/predict", response_model=HousePredictionResult)
async def predict_house_price(
    request: Request,
    address: str = Form(...),
    area_sqft: float = Form(...),
    rooms: int = Form(...),
    image: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HousePredictionResult:
    image_relative_path = await save_upload_file(image, "house")
    return await service.create_prediction(
        db,
        user=current_user,
        image_relative_path=image_relative_path,
        address=address,
        area_sqft=area_sqft,
        rooms=rooms,
        base_url=str(request.base_url).rstrip("/"),
    )


@router.get("/history", response_model=list[HousePredictionResponse])
def house_history(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[HousePredictionResponse]:
    return service.list_history(db, current_user.id)
