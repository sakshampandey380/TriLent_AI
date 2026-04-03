from functools import lru_cache

import torch
from sqlalchemy.orm import Session
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from app.config import settings
from app.database import crud
from app.database.models import User
from app.models.schemas.house_schema import HouseImageInsights, HousePredictionResult, HousePredictionResponse
from app.services.image_service import ImageService
from app.storage.upload import build_public_asset_url
from app.utils.geolocation import geocode_address


class HousePriceNet(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.image_encoder = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(16, 32, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.Conv2d(32, 48, kernel_size=3, stride=2, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
        )
        self.structured_encoder = nn.Sequential(
            nn.Linear(4, 16),
            nn.ReLU(),
            nn.Linear(16, 16),
            nn.ReLU(),
        )
        self.regressor = nn.Sequential(
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
        )

    def forward(self, image_tensor: torch.Tensor, structured_tensor: torch.Tensor) -> torch.Tensor:
        image_features = self.image_encoder(image_tensor)
        structured_features = self.structured_encoder(structured_tensor)
        return self.regressor(torch.cat([image_features, structured_features], dim=1))


def _generate_house_sample() -> tuple[torch.Tensor, torch.Tensor, float]:
    area_sqft = torch.empty(1).uniform_(550, 5200).item()
    rooms = int(torch.randint(1, 8, (1,)).item())
    latitude = torch.empty(1).uniform_(-45, 45).item()
    longitude = torch.empty(1).uniform_(-120, 120).item()
    appeal = torch.rand(1).item()

    image = (torch.rand(3, 64, 64) * 0.15) + (appeal * 0.7)
    if appeal > 0.55:
        image[:, 14:50, 16:48] += 0.15
    if appeal > 0.72:
        image[:, 22:42, 24:40] += 0.1
    image = image.clamp(0.0, 1.0)

    location_score = (1 - abs(latitude) / 90.0) * 0.55 + (1 - abs(longitude) / 180.0) * 0.45
    price = (
        45000
        + (area_sqft * 185)
        + (rooms * 14000)
        + (appeal * 65000)
        + (location_score * 35000)
        + torch.empty(1).normal_(0, 8500).item()
    )

    structured = torch.tensor([latitude, longitude, area_sqft, float(rooms)], dtype=torch.float32)
    return image.float(), structured, max(price, 30000.0)


def bootstrap_house_model(force: bool = False) -> None:
    settings.ensure_runtime_directories()
    if settings.house_model_path.exists() and settings.house_model_path.stat().st_size > 256 and not force:
        return

    torch.manual_seed(21)
    model = HousePriceNet()

    images = []
    structured_rows = []
    targets = []
    for _ in range(256):
        image, structured, price = _generate_house_sample()
        images.append(image)
        structured_rows.append(structured)
        targets.append(price / 1000.0)

    image_tensor = torch.stack(images)
    structured_tensor = torch.stack(structured_rows)
    target_tensor = torch.tensor(targets, dtype=torch.float32).unsqueeze(1)

    mean = structured_tensor.mean(dim=0)
    std = structured_tensor.std(dim=0) + 1e-6
    normalized_structured = (structured_tensor - mean) / std

    dataset = TensorDataset(image_tensor, normalized_structured, target_tensor)
    loader = DataLoader(dataset, batch_size=32, shuffle=True)

    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(18):
        for batch_images, batch_structured, batch_targets in loader:
            optimizer.zero_grad()
            predictions = model(batch_images, batch_structured)
            loss = loss_fn(predictions, batch_targets)
            loss.backward()
            optimizer.step()

    torch.save(
        {
            "state_dict": model.state_dict(),
            "structured_mean": mean,
            "structured_std": std,
        },
        settings.house_model_path,
    )


@lru_cache(maxsize=1)
def load_house_bundle() -> tuple[HousePriceNet, torch.Tensor, torch.Tensor]:
    bootstrap_house_model()
    checkpoint = torch.load(settings.house_model_path, map_location="cpu")
    model = HousePriceNet()
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint["structured_mean"].float(), checkpoint["structured_std"].float()


def ensure_house_model() -> None:
    try:
        load_house_bundle()
    except Exception:
        load_house_bundle.cache_clear()
        bootstrap_house_model(force=True)
        load_house_bundle()


class HousePredictionService:
    def __init__(self) -> None:
        self.image_service = ImageService()

    async def create_prediction(
        self,
        db: Session,
        *,
        user: User,
        image_relative_path: str,
        address: str,
        area_sqft: float,
        rooms: int,
        base_url: str,
    ) -> HousePredictionResult:
        latitude, longitude, geocode_source, location_label = await geocode_address(address)
        insights = self.image_service.get_house_image_insights(image_relative_path)
        image_tensor = self.image_service.get_model_tensor(image_relative_path)

        model, structured_mean, structured_std = load_house_bundle()
        structured_tensor = torch.tensor(
            [[latitude, longitude, area_sqft, float(rooms)]],
            dtype=torch.float32,
        )
        normalized_structured = (structured_tensor - structured_mean.unsqueeze(0)) / structured_std.unsqueeze(0)

        with torch.no_grad():
            model_price = float(model(image_tensor, normalized_structured).item() * 1000.0)

        heuristic_price = (
            50000
            + (area_sqft * 180)
            + (rooms * 12000)
            + (insights["curb_appeal_score"] * 55000)
            + ((1 - min(abs(latitude) / 90.0, 1.0)) * 18000)
            + ((1 - min(abs(longitude) / 180.0, 1.0)) * 14000)
        )
        predicted_price = round(max(30000.0, (model_price * 0.62) + (heuristic_price * 0.38)), 2)
        confidence_score = round(
            min(
                0.94,
                max(
                    0.57,
                    0.58
                    + (insights["curb_appeal_score"] * 0.22)
                    + (0.08 if geocode_source == "opencage" else 0.0),
                ),
            ),
            2,
        )

        image_url = build_public_asset_url(base_url, image_relative_path)
        record = crud.create_house_prediction(
            db,
            user_id=user.id,
            image_url=image_url,
            address=address,
            latitude=latitude,
            longitude=longitude,
            area_sqft=area_sqft,
            rooms=rooms,
            predicted_price=predicted_price,
        )

        response_record = HousePredictionResponse.model_validate(record)
        return HousePredictionResult(
            prediction=response_record,
            confidence_score=confidence_score,
            geocode_source=geocode_source,
            location_label=location_label,
            image_insights=HouseImageInsights(**insights),
        )

    def list_history(self, db: Session, user_id: int) -> list[HousePredictionResponse]:
        return [HousePredictionResponse.model_validate(row) for row in crud.list_house_predictions(db, user_id)]
