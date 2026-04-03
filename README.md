# TrilNtel AI Backend

TrilNtel AI is a production-style FastAPI backend that combines three AI workflows in one application:

- House price prediction from image plus address context
- Health support chat with profile memory and basic image screening
- Finance forecasting with ROI prediction and business plan generation

The backend uses FastAPI, SQLAlchemy, PostgreSQL, PyTorch, OpenCV, OpenCage, and Groq.

## Project Structure

```text
ai_multi_app/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── routes/
│   ├── services/
│   ├── models/
│   ├── database/
│   ├── utils/
│   ├── storage/
│   └── static/
├── migrations/
├── requirements.txt
├── dockerfile
└── README.md
```

## Features

- JWT authentication with register, login, and current-user endpoints
- House prediction pipeline using OpenCage geocoding, OpenCV image analysis, and a PyTorch CNN regressor
- Health profile storage, chat memory, Groq-powered suggestions, OpenCV visual screening, and a PyTorch risk scorer
- Finance profile storage, ROI forecasting with PyTorch, Groq business planning, and idea history tracking
- Local image upload pipeline exposed through FastAPI static storage
- Runtime model bootstrapping that generates `.pt` artifacts automatically on first app startup
- Branded app metadata and static TrilNtel AI logo asset

## Environment Setup

Recommended runtime: Python 3.11. The included Docker image already uses Python 3.11, which is the safest option for FastAPI plus PyTorch compatibility.

1. Create PostgreSQL database `trilntel_ai`.
2. Copy `.env.example` to `.env` if you want to rotate secrets or change database credentials. All environment variables use the `TRILNTEL_` prefix to avoid collisions with machine-level variables.
3. Update `DATABASE_URL` if your PostgreSQL user, password, host, or port are different.
4. If you want to reuse your current MySQL/XAMPP schema temporarily, the SQLAlchemy models are compatible, but this project is configured for PostgreSQL by default.

## Install and Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs:

- Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/healthz`
- Branding: `http://127.0.0.1:8000/branding`

## Docker Run

```bash
docker build -t trilntel-ai .
docker run --env-file .env -p 8000:8000 trilntel-ai
```

## PostgreSQL Schema

Use `migrations/init_schema.sql` if you want to create the tables manually. The app also auto-creates tables on startup with SQLAlchemy.

## Model Behavior

The included PyTorch models are intentionally simple and lightweight.

- `house_price_model.pt`: synthetic-data CNN regressor for image plus structured house features
- `health_model.pt`: synthetic-data classifier for wellness risk probabilities
- `finance_model.pt`: synthetic-data regressor for business ROI forecasting

If the `.pt` files are missing or empty, the app bootstraps them automatically during startup.

## API Flow

### 1. Register User

`POST /api/v1/auth/register`

```json
{
  "name": "Aman Sharma",
  "email": "aman@example.com",
  "password": "StrongPass123",
  "country": "India",
  "age": 28,
  "height": 173,
  "weight": 72
}
```

### 2. Login User

`POST /api/v1/auth/login`

Body type: `x-www-form-urlencoded`

- `username=aman@example.com`
- `password=StrongPass123`

### 3. House Prediction

`POST /api/v1/house/predict`

Body type: `form-data`

- `address`: `221B Baker Street, London`
- `area_sqft`: `1750`
- `rooms`: `3`
- `image`: upload a house image file

### 4. Health Profile

`POST /api/v1/health/profile`

```json
{
  "issues": "Seasonal allergies and occasional lower back pain"
}
```

### 5. Health Chat

`POST /api/v1/health/chat`

Body type: `form-data`

- `message`: `I have had a headache and low energy since yesterday.`
- `image`: optional upload for basic visible screening

### 6. Finance Profile

`POST /api/v1/finance/profile`

```json
{
  "job": "Software Engineer",
  "income": 3200,
  "savings": 14000,
  "expenses": 1600
}
```

### 7. Finance Forecast

`POST /api/v1/finance/forecast`

```json
{
  "idea": "An AI SaaS platform that helps small clinics automate appointment reminders and follow-ups."
}
```

## Postman Testing Notes

- Add `Authorization: Bearer <token>` for every route except register and login.
- Use `form-data` only on endpoints that accept file uploads.
- Health suggestions are not medical diagnoses.
- Finance and house predictions are probabilistic estimates, not guarantees.

## Production Notes

- Replace `SECRET_KEY` in `.env` before deploying.
- Restrict `CORS_ORIGINS` instead of using `*` in production.
- Store uploads in S3 or another object store if you scale beyond local development.
- Add Alembic migrations if you want versioned schema evolution.
- Rotate API keys if this project is ever pushed to a public repository.
