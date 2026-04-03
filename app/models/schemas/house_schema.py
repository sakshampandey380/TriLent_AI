from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class HousePredictionInput(BaseModel):
    address: str = Field(..., min_length=5)
    area_sqft: float = Field(..., gt=100)
    rooms: int = Field(..., ge=1, le=25)


class HouseImageInsights(BaseModel):
    brightness: float
    contrast: float
    sharpness: float
    edge_density: float
    curb_appeal_score: float


class HousePredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str
    address: str
    latitude: float
    longitude: float
    area_sqft: float
    rooms: int
    predicted_price: float
    created_at: datetime


class HousePredictionResult(BaseModel):
    prediction: HousePredictionResponse
    confidence_score: float
    geocode_source: str
    location_label: str
    image_insights: HouseImageInsights
