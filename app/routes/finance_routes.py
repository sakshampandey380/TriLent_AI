from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.dependencies import get_current_user
from app.models.schemas.finance_schema import (
    FinanceForecastResponse,
    FinanceIdeaHistoryItem,
    FinanceIdeaRequest,
    FinanceProfileRequest,
    FinanceProfileResponse,
)
from app.services.finance_service import FinanceService


router = APIRouter(prefix="/finance", tags=["Finance"])
service = FinanceService()


@router.post("/profile", response_model=FinanceProfileResponse)
def upsert_finance_profile(
    payload: FinanceProfileRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FinanceProfileResponse:
    return service.upsert_profile(db, current_user.id, payload)


@router.get("/profile", response_model=FinanceProfileResponse)
def get_finance_profile(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> FinanceProfileResponse:
    return service.get_profile(db, current_user.id)


@router.post("/forecast", response_model=FinanceForecastResponse)
async def forecast_business_idea(
    payload: FinanceIdeaRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FinanceForecastResponse:
    return await service.forecast_idea(db, current_user.id, payload.idea)


@router.get("/ideas", response_model=list[FinanceIdeaHistoryItem])
def finance_ideas(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> list[FinanceIdeaHistoryItem]:
    return service.list_ideas(db, current_user.id)
