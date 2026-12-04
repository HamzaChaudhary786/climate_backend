from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.prediction_service import prediction_service

router = APIRouter(prefix="/predict", tags=["Prediction"])

@router.post("", response_model=PredictionResponse, status_code=status.HTTP_200_OK)
def predict_wheat_production(request: PredictionRequest):
    """
    Generates district wheat production forecast in 1000 Metric Tons using the trained
    Gradient Boosting model. Resolves required baseline features and applies exact
    one-hot spatial encoding and numerical imputation.
    """
    try:
        result = prediction_service.predict_wheat_production(request)
        return PredictionResponse(
            success=True,
            prediction=result,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while computing the prediction: {str(e)}"
        )
