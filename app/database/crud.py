from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import models


def get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.scalar(select(models.User).where(models.User.email == email.lower().strip()))


def get_user_by_id(db: Session, user_id: int) -> models.User | None:
    return db.get(models.User, user_id)


def create_user(
    db: Session,
    *,
    name: str,
    email: str,
    password: str,
    country: str | None = None,
    age: int | None = None,
    height: float | None = None,
    weight: float | None = None,
    profile_image: str | None = None,
) -> models.User:
    user = models.User(
        name=name,
        email=email.lower().strip(),
        password=password,
        country=country,
        age=age,
        height=height,
        weight=weight,
        profile_image=profile_image,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_house_prediction(
    db: Session,
    *,
    user_id: int,
    image_url: str,
    address: str,
    latitude: float,
    longitude: float,
    area_sqft: float,
    rooms: int,
    predicted_price: float,
) -> models.HousePrediction:
    record = models.HousePrediction(
        user_id=user_id,
        image_url=image_url,
        address=address,
        latitude=latitude,
        longitude=longitude,
        area_sqft=area_sqft,
        rooms=rooms,
        predicted_price=predicted_price,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_house_predictions(db: Session, user_id: int) -> list[models.HousePrediction]:
    stmt = (
        select(models.HousePrediction)
        .where(models.HousePrediction.user_id == user_id)
        .order_by(desc(models.HousePrediction.created_at))
    )
    return list(db.scalars(stmt).all())


def get_latest_health_profile(db: Session, user_id: int) -> models.HealthProfile | None:
    stmt = (
        select(models.HealthProfile)
        .where(models.HealthProfile.user_id == user_id)
        .order_by(desc(models.HealthProfile.created_at))
        .limit(1)
    )
    return db.scalar(stmt)


def upsert_health_profile(db: Session, *, user_id: int, issues: str | None) -> models.HealthProfile:
    profile = get_latest_health_profile(db, user_id)
    if profile:
        profile.issues = issues
        db.add(profile)
    else:
        profile = models.HealthProfile(user_id=user_id, issues=issues)
        db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def create_health_chat(db: Session, *, user_id: int, message: str, response: str) -> models.HealthChat:
    chat = models.HealthChat(user_id=user_id, message=message, response=response)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def list_health_chat_history(db: Session, user_id: int, limit: int = 10) -> list[models.HealthChat]:
    stmt = (
        select(models.HealthChat)
        .where(models.HealthChat.user_id == user_id)
        .order_by(desc(models.HealthChat.created_at))
        .limit(limit)
    )
    records = list(db.scalars(stmt).all())
    records.reverse()
    return records


def get_latest_finance_profile(db: Session, user_id: int) -> models.FinanceProfile | None:
    stmt = (
        select(models.FinanceProfile)
        .where(models.FinanceProfile.user_id == user_id)
        .order_by(desc(models.FinanceProfile.created_at))
        .limit(1)
    )
    return db.scalar(stmt)


def upsert_finance_profile(
    db: Session,
    *,
    user_id: int,
    job: str,
    income: float,
    savings: float,
    expenses: float,
    financial_condition: str,
) -> models.FinanceProfile:
    profile = get_latest_finance_profile(db, user_id)
    if profile:
        profile.job = job
        profile.income = income
        profile.savings = savings
        profile.expenses = expenses
        profile.financial_condition = financial_condition
        db.add(profile)
    else:
        profile = models.FinanceProfile(
            user_id=user_id,
            job=job,
            income=income,
            savings=savings,
            expenses=expenses,
            financial_condition=financial_condition,
        )
        db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def create_finance_idea(
    db: Session,
    *,
    user_id: int,
    idea: str,
    prediction: str,
    roi: float,
) -> models.FinanceIdea:
    finance_idea = models.FinanceIdea(
        user_id=user_id,
        idea=idea,
        prediction=prediction,
        roi=roi,
    )
    db.add(finance_idea)
    db.commit()
    db.refresh(finance_idea)
    return finance_idea


def list_finance_ideas(db: Session, user_id: int) -> list[models.FinanceIdea]:
    stmt = (
        select(models.FinanceIdea)
        .where(models.FinanceIdea.user_id == user_id)
        .order_by(desc(models.FinanceIdea.created_at))
    )
    return list(db.scalars(stmt).all())
