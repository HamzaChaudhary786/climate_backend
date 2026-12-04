import time
from fastapi import APIRouter, status
from app.services.model_service import model_service
from app.services.data_service import data_service
from app.config import settings

router = APIRouter(tags=["Health & Status"])
START_TIME = time.time()

@router.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """
    Health check endpoint verifying model readiness, dataset availability, and service uptime.
    """
    model_meta = model_service.get_metadata()
    data_ready = data_service.is_ready

    is_healthy = model_meta["is_ready"] and data_ready
    uptime_seconds = int(time.time() - START_TIME)

    return {
        "status": "healthy" if is_healthy else "degraded",
        "environment": settings.ENVIRONMENT,
        "version": settings.VERSION,
        "uptime_seconds": uptime_seconds,
        "model": model_meta,
        "data": {
            "is_ready": data_ready,
            "districts_count": len(data_service.districts) if data_ready else 0,
            "years_available": data_service.years if data_ready else []
        }
    }
