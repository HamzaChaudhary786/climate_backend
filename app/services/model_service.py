import logging
from typing import List, Optional, Any, Dict
import joblib
from app.config import settings

logger = logging.getLogger("pacis.model_service")

class ModelService:
    _instance: Optional["ModelService"] = None

    def __init__(self):
        self.model: Optional[Any] = None
        self.features: Optional[List[str]] = None
        self.model_name: Optional[str] = None
        self.is_ready: bool = False
        self.error_message: Optional[str] = None

    @classmethod
    def get_instance(cls) -> "ModelService":
        if cls._instance is None:
            cls._instance = ModelService()
        return cls._instance

    def load_artifacts(self) -> None:
        """Loads model and feature order list from disk once during startup."""
        try:
            logger.info(f"Loading model features from: {settings.FEATURES_PATH}")
            if not settings.FEATURES_PATH.exists():
                raise FileNotFoundError(f"Features file not found at {settings.FEATURES_PATH}")
            self.features = joblib.load(settings.FEATURES_PATH)

            logger.info(f"Loading ML model from: {settings.MODEL_PATH}")
            if not settings.MODEL_PATH.exists():
                raise FileNotFoundError(f"Model file not found at {settings.MODEL_PATH}")
            self.model = joblib.load(settings.MODEL_PATH)

            self.model_name = type(self.model).__name__
            self.is_ready = True
            logger.info(f"Model '{self.model_name}' successfully loaded with {len(self.features)} features.")
        except Exception as e:
            self.is_ready = False
            self.error_message = str(e)
            logger.error(f"Failed to load ML artifacts: {e}", exc_info=True)
            raise

    def get_model(self) -> Any:
        if not self.is_ready or self.model is None:
            raise RuntimeError(f"Model is not ready. {self.error_message or 'Artifacts not loaded.'}")
        return self.model

    def get_features(self) -> List[str]:
        if not self.is_ready or self.features is None:
            raise RuntimeError(f"Features are not ready. {self.error_message or 'Artifacts not loaded.'}")
        return self.features

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "model_type": self.model_name,
            "feature_count": len(self.features) if self.features else 0,
            "is_ready": self.is_ready,
            "algorithm": "GradientBoostingRegressor",
            "framework": "scikit-learn",
            "target": "District_Wheat_Production_1000MT",
            "target_unit": "1000 Metric Tons",
            "performance": {
                "test_r2": 0.9602,
                "test_rmse": 52.83,
                "test_year": 2016
            }
        }

model_service = ModelService.get_instance()
