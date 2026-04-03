from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FinanceProfileRequest(BaseModel):
    job: str = Field(..., min_length=2, max_length=100)
    income: float = Field(..., ge=0)
    savings: float = Field(..., ge=0)
    expenses: float = Field(..., ge=0)


class FinanceProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    job: str
    income: float
    savings: float
    expenses: float
    financial_condition: str
    created_at: datetime


class FinanceIdeaRequest(BaseModel):
    idea: str = Field(..., min_length=10, max_length=4000)


class FinanceForecastResponse(BaseModel):
    profile: FinanceProfileResponse
    idea: str
    roi: float
    risk_level: str
    prediction: str
    business_plan: str
    confidence_score: float


class FinanceIdeaHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    idea: str
    prediction: str
    roi: float
    created_at: datetime
