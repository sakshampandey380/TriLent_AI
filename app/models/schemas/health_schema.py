from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class HealthProfileRequest(BaseModel):
    issues: str | None = Field(default=None, max_length=3000)


class HealthProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    issues: str | None = None
    created_at: datetime


class HealthChatResponse(BaseModel):
    message: str
    response: str
    risk_band: str
    model_probabilities: dict[str, float]
    visible_flags: list[str]
    disclaimer: str


class HealthChatHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    message: str
    response: str
    created_at: datetime
