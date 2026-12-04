import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.services.model_service import model_service
from app.services.data_service import data_service
from app.api.routes.health import router as health_router
from app.api.routes.districts import router as districts_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.prediction import router as prediction_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("pacis.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager: loads artifacts on startup."""
    logger.info("Starting up PACIS Backend Application...")
    try:
        model_service.load_artifacts()
        data_service.load_data()
        logger.info("All PACIS ML models and datasets initialized successfully.")
    except Exception as e:
        logger.error(f"Critical error during startup artifact loading: {e}", exc_info=True)
    yield
    logger.info("Shutting down PACIS Backend Application...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = " -> ".join([str(l) for l in err.get("loc", [])])
        msg = err.get("msg")
        errors.append(f"{loc}: {msg}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": "Validation Error",
            "details": errors
        }
    )

# Global internal server error handler
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error processing {request.method} {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal Server Error",
            "message": "An unexpected error occurred while processing your request. Please try again later."
        }
    )

# Root route
@app.get("/", tags=["Root"])
def root():
    return {
        "system": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online",
        "documentation": "/docs",
        "endpoints": {
            "health": "/health",
            "districts": f"{settings.API_V1_PREFIX}/districts",
            "analytics_overview": f"{settings.API_V1_PREFIX}/analytics/overview",
            "production_analytics": f"{settings.API_V1_PREFIX}/analytics/production",
            "climate_analytics": f"{settings.API_V1_PREFIX}/analytics/climate",
            "historical_records": f"{settings.API_V1_PREFIX}/historical",
            "prediction": f"{settings.API_V1_PREFIX}/predict"
        }
    }

# Health routes at root and API prefix
app.include_router(health_router)
app.include_router(health_router, prefix=settings.API_V1_PREFIX)

# API v1 routes
app.include_router(districts_router, prefix=settings.API_V1_PREFIX)
app.include_router(analytics_router, prefix=settings.API_V1_PREFIX)
app.include_router(prediction_router, prefix=settings.API_V1_PREFIX)
