from functools import lru_cache

import torch
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from app.config import settings
from app.database import crud
from app.database.models import User
from app.models.schemas.health_schema import HealthChatHistoryItem, HealthChatResponse, HealthProfileRequest, HealthProfileResponse
from app.services.image_service import ImageService
from app.utils.llm_helper import generate_chat_completion


class HealthRiskNet(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(7, 24),
            nn.ReLU(),
            nn.Linear(24, 16),
            nn.ReLU(),
            nn.Linear(16, 3),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.network(features)


def _normalize_height(height: float | None) -> float:
    if not height:
        return 0.0
    return height / 100.0 if height > 3 else height


def _compute_bmi(height: float | None, weight: float | None) -> float:
    if not height or not weight:
        return 0.0
    normalized_height = _normalize_height(height)
    if normalized_height <= 0:
        return 0.0
    return weight / (normalized_height * normalized_height)


def _symptom_score(message: str) -> float:
    message_text = message.lower()
    symptom_keywords = [
        "pain",
        "fever",
        "cough",
        "headache",
        "weak",
        "tired",
        "rash",
        "itch",
        "swelling",
        "dizzy",
        "stress",
    ]
    score = sum(1 for keyword in symptom_keywords if keyword in message_text)
    return min(score / 6.0, 1.0)


def _urgent_flag(message: str) -> bool:
    message_text = message.lower()
    urgent_keywords = [
        "chest pain",
        "shortness of breath",
        "cannot breathe",
        "faint",
        "seizure",
        "stroke",
        "bleeding",
        "unconscious",
    ]
    return any(keyword in message_text for keyword in urgent_keywords)


def _generate_health_sample() -> tuple[torch.Tensor, torch.Tensor]:
    age = torch.empty(1).uniform_(18, 80).item()
    bmi = torch.empty(1).uniform_(16, 38).item()
    symptom_score = torch.empty(1).uniform_(0, 1).item()
    urgency_score = torch.empty(1).uniform_(0, 1).item()
    redness = torch.empty(1).uniform_(0, 1).item()
    posture = torch.empty(1).uniform_(0, 1).item()
    darkness = torch.empty(1).uniform_(0, 1).item()

    lifestyle = min(max(0.08 + ((bmi - 22) / 20) + (symptom_score * 0.35) + (darkness * 0.2), 0.0), 1.0)
    skin = min(max(0.05 + (redness * 0.9) + (symptom_score * 0.1), 0.0), 1.0)
    posture_risk = min(max(0.05 + (posture * 1.0) + (age / 100.0 * 0.15), 0.0), 1.0)

    features = torch.tensor(
        [age / 100.0, bmi / 50.0, symptom_score, urgency_score, redness, posture, darkness],
        dtype=torch.float32,
    )
    targets = torch.tensor([lifestyle, skin, posture_risk], dtype=torch.float32)
    return features, targets


def bootstrap_health_model(force: bool = False) -> None:
    settings.ensure_runtime_directories()
    if settings.health_model_path.exists() and settings.health_model_path.stat().st_size > 256 and not force:
        return

    torch.manual_seed(12)
    model = HealthRiskNet()

    rows = []
    targets = []
    for _ in range(320):
        features, target = _generate_health_sample()
        rows.append(features)
        targets.append(target)

    feature_tensor = torch.stack(rows)
    target_tensor = torch.stack(targets)
    mean = feature_tensor.mean(dim=0)
    std = feature_tensor.std(dim=0) + 1e-6
    normalized = (feature_tensor - mean) / std

    dataset = TensorDataset(normalized, target_tensor)
    loader = DataLoader(dataset, batch_size=32, shuffle=True)

    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.BCEWithLogitsLoss()

    model.train()
    for _ in range(28):
        for batch_features, batch_targets in loader:
            optimizer.zero_grad()
            logits = model(batch_features)
            loss = loss_fn(logits, batch_targets)
            loss.backward()
            optimizer.step()

    torch.save(
        {
            "state_dict": model.state_dict(),
            "feature_mean": mean,
            "feature_std": std,
        },
        settings.health_model_path,
    )


@lru_cache(maxsize=1)
def load_health_bundle() -> tuple[HealthRiskNet, torch.Tensor, torch.Tensor]:
    bootstrap_health_model()
    checkpoint = torch.load(settings.health_model_path, map_location="cpu")
    model = HealthRiskNet()
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint["feature_mean"].float(), checkpoint["feature_std"].float()


def ensure_health_model() -> None:
    try:
        load_health_bundle()
    except Exception:
        load_health_bundle.cache_clear()
        bootstrap_health_model(force=True)
        load_health_bundle()


class HealthService:
    def __init__(self) -> None:
        self.image_service = ImageService()

    def upsert_profile(self, db: Session, user_id: int, payload: HealthProfileRequest) -> HealthProfileResponse:
        profile = crud.upsert_health_profile(db, user_id=user_id, issues=payload.issues)
        return HealthProfileResponse.model_validate(profile)

    def get_profile(self, db: Session, user_id: int) -> HealthProfileResponse:
        profile = crud.get_latest_health_profile(db, user_id)
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Health profile not found.")
        return HealthProfileResponse.model_validate(profile)

    async def chat(
        self,
        db: Session,
        *,
        user: User,
        message: str,
        image_relative_path: str | None = None,
    ) -> HealthChatResponse:
        profile = crud.get_latest_health_profile(db, user.id)
        history = crud.list_health_chat_history(db, user.id, settings.chat_history_window)

        if image_relative_path:
            visible_analysis = self.image_service.get_health_image_insights(image_relative_path)
        else:
            visible_analysis = {
                "flags": ["No image uploaded for visual screening."],
                "redness_score": 0.0,
                "darkness_score": 0.0,
                "posture_score": 0.0,
            }

        bmi = _compute_bmi(user.height, user.weight)
        symptom_score = _symptom_score(message)
        urgent = _urgent_flag(message)
        urgency_score = 1.0 if urgent else min(symptom_score + 0.15, 0.85)

        feature_vector = torch.tensor(
            [
                (user.age or 30) / 100.0,
                bmi / 50.0,
                symptom_score,
                urgency_score,
                float(visible_analysis["redness_score"]),
                float(visible_analysis["posture_score"]),
                float(visible_analysis["darkness_score"]),
            ],
            dtype=torch.float32,
        )

        model, feature_mean, feature_std = load_health_bundle()
        normalized = (feature_vector - feature_mean) / feature_std
        with torch.no_grad():
            probabilities = torch.sigmoid(model(normalized.unsqueeze(0))).squeeze(0)

        model_probabilities = {
            "lifestyle_strain": round(float(probabilities[0]), 3),
            "skin_irritation": round(float(probabilities[1]), 3),
            "posture_concern": round(float(probabilities[2]), 3),
        }

        highest_risk = max(model_probabilities.values())
        if urgent or highest_risk >= 0.8:
            risk_band = "High"
        elif highest_risk >= 0.45:
            risk_band = "Moderate"
        else:
            risk_band = "Low"

        history_text = "\n".join(
            f"User: {item.message}\nAssistant: {item.response}" for item in history[-settings.chat_history_window :]
        )
        issues_text = profile.issues if profile else "No stored health issues."
        llm_response = await generate_chat_completion(
            system_prompt=(
                "You are a careful health support assistant for TrilNtel AI. You must not diagnose. "
                "You can only offer general wellness suggestions, safety guidance, and encourage professional care when needed."
            ),
            user_prompt=(
                f"User age: {user.age or 'unknown'}\n"
                f"BMI estimate: {round(bmi, 2) if bmi else 'unknown'}\n"
                f"Stored issues: {issues_text}\n"
                f"Visible flags: {', '.join(visible_analysis['flags'])}\n"
                f"Recent chat history:\n{history_text or 'No prior history.'}\n"
                f"New user message: {message}\n"
                "Provide short suggestions, self-care tips, and when to seek professional help."
            ),
            temperature=0.2,
            max_tokens=420,
        )

        if not llm_response:
            llm_response = (
                "Possible next steps:\n"
                "- Rest, hydrate, and track when the symptoms started and whether they are getting worse.\n"
                "- Avoid self-medicating aggressively without a clinician if symptoms are new or persistent.\n"
                "- If the issue continues, worsens, or affects breathing, pain, vision, or mobility, seek medical care promptly."
            )

        if urgent:
            llm_response = (
                "Your message includes symptoms that can be serious. Please seek urgent in-person medical evaluation or emergency care now, especially if symptoms are active or worsening.\n\n"
                + llm_response
            )

        disclaimer = "This response is not a diagnosis. It is general wellness guidance and should not replace a licensed clinician."
        stored_response = f"{llm_response}\n\n{disclaimer}"
        crud.create_health_chat(db, user_id=user.id, message=message, response=stored_response)

        return HealthChatResponse(
            message=message,
            response=llm_response,
            risk_band=risk_band,
            model_probabilities=model_probabilities,
            visible_flags=list(visible_analysis["flags"]),
            disclaimer=disclaimer,
        )

    def list_history(self, db: Session, user_id: int) -> list[HealthChatHistoryItem]:
        return [HealthChatHistoryItem.model_validate(row) for row in crud.list_health_chat_history(db, user_id, 20)]
