from functools import lru_cache

import torch
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from app.config import settings
from app.database import crud
from app.models.schemas.finance_schema import (
    FinanceForecastResponse,
    FinanceIdeaHistoryItem,
    FinanceProfileRequest,
    FinanceProfileResponse,
)
from app.utils.llm_helper import generate_chat_completion


class FinanceRoiNet(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(8, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.network(features)


def job_stability_score(job: str) -> float:
    job_text = job.lower()
    stable_keywords = ["engineer", "developer", "doctor", "teacher", "manager", "analyst", "consultant"]
    dynamic_keywords = ["freelance", "creator", "founder", "artist", "trader"]

    score = 0.55
    if any(keyword in job_text for keyword in stable_keywords):
        score += 0.2
    if any(keyword in job_text for keyword in dynamic_keywords):
        score -= 0.08
    return max(0.2, min(score, 0.95))


def idea_quality_score(idea: str) -> float:
    idea_text = idea.lower()
    strategic_keywords = [
        "ai",
        "automation",
        "subscription",
        "saas",
        "health",
        "fintech",
        "b2b",
        "marketplace",
        "education",
        "analytics",
    ]
    keyword_hits = sum(1 for keyword in strategic_keywords if keyword in idea_text)
    length_factor = min(len(idea_text.split()) / 40.0, 1.0)
    return max(0.15, min(0.95, 0.25 + (keyword_hits * 0.08) + (length_factor * 0.25)))


def compute_financial_condition(income: float, savings: float, expenses: float) -> str:
    disposable_income = income - expenses
    savings_rate = savings / income if income > 0 else 0
    runway_months = savings / max(expenses, 1)

    if disposable_income > income * 0.3 and runway_months >= 8:
        return "Strong"
    if disposable_income >= 0 and runway_months >= 4:
        return "Stable"
    if disposable_income >= -income * 0.15 and runway_months >= 2:
        return "Tight"
    return "At Risk"


def _finance_features(job: str, income: float, savings: float, expenses: float, idea: str) -> torch.Tensor:
    disposable_income = income - expenses
    savings_ratio = savings / max(income, 1.0)
    expense_ratio = expenses / max(income, 1.0)
    runway_months = savings / max(expenses, 1.0)
    features = [
        income / 1000.0,
        savings / 1000.0,
        expenses / 1000.0,
        disposable_income / max(income, 1.0),
        savings_ratio,
        min(runway_months / 12.0, 2.0),
        job_stability_score(job),
        idea_quality_score(idea),
    ]
    return torch.tensor(features, dtype=torch.float32)


def _generate_finance_sample() -> tuple[torch.Tensor, float]:
    income = torch.empty(1).uniform_(1200, 18000).item()
    expenses = torch.empty(1).uniform_(600, income * 0.95).item()
    savings = torch.empty(1).uniform_(200, income * 10).item()
    job_score = torch.empty(1).uniform_(0.25, 0.95).item()
    idea_score = torch.empty(1).uniform_(0.15, 0.95).item()
    disposable_ratio = (income - expenses) / income
    savings_ratio = savings / income
    runway = savings / max(expenses, 1)

    features = torch.tensor(
        [
            income / 1000.0,
            savings / 1000.0,
            expenses / 1000.0,
            disposable_ratio,
            savings_ratio,
            min(runway / 12.0, 2.0),
            job_score,
            idea_score,
        ],
        dtype=torch.float32,
    )
    roi = (
        6
        + (idea_score * 34)
        + (job_score * 18)
        + (min(savings_ratio, 3.0) * 15)
        + (min(runway / 12.0, 1.0) * 18)
        - ((expenses / income) * 22)
        + torch.empty(1).normal_(0, 4).item()
    )
    return features, max(-10.0, min(roi, 120.0))


def bootstrap_finance_model(force: bool = False) -> None:
    settings.ensure_runtime_directories()
    if settings.finance_model_path.exists() and settings.finance_model_path.stat().st_size > 256 and not force:
        return

    torch.manual_seed(9)
    model = FinanceRoiNet()

    rows = []
    targets = []
    for _ in range(320):
        features, roi = _generate_finance_sample()
        rows.append(features)
        targets.append(roi)

    feature_tensor = torch.stack(rows)
    target_tensor = torch.tensor(targets, dtype=torch.float32).unsqueeze(1)
    mean = feature_tensor.mean(dim=0)
    std = feature_tensor.std(dim=0) + 1e-6
    normalized = (feature_tensor - mean) / std

    dataset = TensorDataset(normalized, target_tensor)
    loader = DataLoader(dataset, batch_size=32, shuffle=True)

    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(30):
        for batch_features, batch_targets in loader:
            optimizer.zero_grad()
            predictions = model(batch_features)
            loss = loss_fn(predictions, batch_targets)
            loss.backward()
            optimizer.step()

    torch.save(
        {
            "state_dict": model.state_dict(),
            "feature_mean": mean,
            "feature_std": std,
        },
        settings.finance_model_path,
    )


@lru_cache(maxsize=1)
def load_finance_bundle() -> tuple[FinanceRoiNet, torch.Tensor, torch.Tensor]:
    bootstrap_finance_model()
    checkpoint = torch.load(settings.finance_model_path, map_location="cpu")
    model = FinanceRoiNet()
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint["feature_mean"].float(), checkpoint["feature_std"].float()


def ensure_finance_model() -> None:
    try:
        load_finance_bundle()
    except Exception:
        load_finance_bundle.cache_clear()
        bootstrap_finance_model(force=True)
        load_finance_bundle()


class FinanceService:
    def upsert_profile(self, db: Session, user_id: int, payload: FinanceProfileRequest) -> FinanceProfileResponse:
        financial_condition = compute_financial_condition(payload.income, payload.savings, payload.expenses)
        profile = crud.upsert_finance_profile(
            db,
            user_id=user_id,
            job=payload.job,
            income=payload.income,
            savings=payload.savings,
            expenses=payload.expenses,
            financial_condition=financial_condition,
        )
        return FinanceProfileResponse.model_validate(profile)

    def get_profile(self, db: Session, user_id: int) -> FinanceProfileResponse:
        profile = crud.get_latest_finance_profile(db, user_id)
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finance profile not found.")
        return FinanceProfileResponse.model_validate(profile)

    async def forecast_idea(self, db: Session, user_id: int, idea: str) -> FinanceForecastResponse:
        profile = crud.get_latest_finance_profile(db, user_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Create a finance profile before forecasting an idea.",
            )

        model, feature_mean, feature_std = load_finance_bundle()
        feature_vector = _finance_features(profile.job, profile.income, profile.savings, profile.expenses, idea)
        normalized = (feature_vector - feature_mean) / feature_std

        with torch.no_grad():
            model_roi = float(model(normalized.unsqueeze(0)).item())

        baseline_roi = (
            8
            + (idea_quality_score(idea) * 28)
            + (job_stability_score(profile.job) * 12)
            + (min(profile.savings / max(profile.expenses, 1.0), 12.0) / 12.0 * 15)
        )
        roi = round(max(-5.0, min((model_roi * 0.68) + (baseline_roi * 0.32), 130.0)), 2)

        if profile.financial_condition == "Strong" and roi >= 35:
            risk_level = "Low"
        elif profile.financial_condition in {"Strong", "Stable"} and roi >= 18:
            risk_level = "Moderate"
        else:
            risk_level = "High"

        prediction = (
            f"Projected ROI is about {roi}% with a {risk_level.lower()} execution risk profile. "
            f"Current personal finance status is {profile.financial_condition.lower()}, so initial investment sizing should stay disciplined."
        )

        business_plan = await generate_chat_completion(
            system_prompt=(
                "You are a startup strategy assistant for TrilNtel AI. Provide concise, practical, "
                "non-hyped business guidance in plain English."
            ),
            user_prompt=(
                f"User job: {profile.job}\n"
                f"Income: {profile.income}\n"
                f"Savings: {profile.savings}\n"
                f"Expenses: {profile.expenses}\n"
                f"Financial condition: {profile.financial_condition}\n"
                f"Predicted ROI: {roi}\n"
                f"Idea: {idea}\n"
                "Create a 4-step business plan, cost discipline advice, and one low-budget validation idea."
            ),
            temperature=0.3,
            max_tokens=450,
        )
        if not business_plan:
            business_plan = (
                "1. Run a small validation sprint with 10-20 target users and measure willingness to pay.\n"
                "2. Cap the first build to one revenue path and one core feature.\n"
                "3. Keep launch spend below one month of savings runway until traction appears.\n"
                "4. Track CAC, retention, and payback period weekly before scaling."
            )

        crud.create_finance_idea(db, user_id=user_id, idea=idea, prediction=prediction, roi=roi)
        confidence_score = round(
            min(0.93, max(0.56, 0.58 + (idea_quality_score(idea) * 0.18) + (0.12 if profile.financial_condition != "At Risk" else 0.0))),
            2,
        )

        return FinanceForecastResponse(
            profile=FinanceProfileResponse.model_validate(profile),
            idea=idea,
            roi=roi,
            risk_level=risk_level,
            prediction=prediction,
            business_plan=business_plan,
            confidence_score=confidence_score,
        )

    def list_ideas(self, db: Session, user_id: int) -> list[FinanceIdeaHistoryItem]:
        return [FinanceIdeaHistoryItem.model_validate(row) for row in crud.list_finance_ideas(db, user_id)]
