from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database.db import Base, engine
from app.config import settings
from app.database.db import Base, engine
print("BOOTSTRAP:", settings.auto_bootstrap_models)  # 👈 HERE
from app.routes.auth_routes import router as auth_router
from app.routes.finance_routes import router as finance_router
from app.routes.health_routes import router as health_router
from app.routes.house_routes import router as house_router
from app.services.finance_service import ensure_finance_model
from app.services.health_service import ensure_health_model
from app.services.house_service import ensure_house_model
from app.storage.upload import ensure_upload_directories


tags_metadata = [
    {"name": "Auth", "description": "JWT authentication and user profile access."},
    {"name": "House Prediction", "description": "House valuation from image and address signals."},
    {"name": "Health", "description": "Health support chat, visual screening, and memory-backed suggestions."},
    {"name": "Finance", "description": "Finance profiling, ROI forecasting, and business planning."},
]


# @asynccontextmanager
# async def lifespan(_: FastAPI):
#     settings.ensure_runtime_directories()
#     ensure_upload_directories()
#     Base.metadata.create_all(bind=engine)
#     if settings.auto_bootstrap_models:
#         ensure_house_model()
#         ensure_health_model()
#         ensure_finance_model()
#     yield

@asynccontextmanager
async def lifespan(_: FastAPI):
    print("APP STARTED ✅")
    yield

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="TrilNtel AI combines house, health, and finance prediction workflows in one FastAPI backend.",
    lifespan=lifespan,
    openapi_tags=tags_metadata,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=str(settings.static_dir)), name="static")

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(house_router, prefix=settings.api_v1_prefix)
app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(finance_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(settings.static_dir / "index.html")


@app.get("/api-info", tags=["System"])
def api_info() -> dict[str, object]:
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "status": "ok",
        "docs": "/docs",
        "logo_url": "/static/trilntel-logo.svg",
        "modules": ["house-price-prediction", "health-support", "finance-forecasting"],
    }


@app.get("/healthz", tags=["System"])
def healthz() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/branding", tags=["System"])
def branding() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "tagline": "Predict Smarter. Live Better.",
        "logo_url": "/static/trilntel-logo.svg",
    }
