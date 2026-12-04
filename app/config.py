import os
import json
from pathlib import Path
from typing import List, Union, Any
from pydantic import field_validator
from pydantic_settings import BaseSettings

# Base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    PROJECT_NAME: str = "Punjab Agricultural & Climate Intelligence System (PACIS)"
    PROJECT_DESCRIPTION: str = (
        "Enterprise Agricultural and Climate Intelligence System for Punjab, "
        "providing historical analytics and predictive machine learning models for district-level wheat production."
    )
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")

    # Paths
    BASE_DIR: Path = BACKEND_DIR
    MODEL_PATH: Path = Path(os.getenv("MODEL_PATH", str(BACKEND_DIR / "models" / "pacis_wheat_model.pkl")))
    FEATURES_PATH: Path = Path(os.getenv("FEATURES_PATH", str(BACKEND_DIR / "models" / "model_features.pkl")))
    DATA_PATH: Path = Path(os.getenv("DATA_PATH", str(BACKEND_DIR / "data" / "punjab_real_official_agro_climate_master.csv")))

    # CORS - supports list or string (JSON array, wildcard, comma-separated)
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://*.vercel.app",
        "*"
    ]

    @field_validator("CORS_ORIGINS", mode="after")
    @classmethod
    def assemble_cors_origins(cls, v: Any) -> List[str]:
        if isinstance(v, str):
            s = v.strip()
            if s.startswith("[") and s.endswith("]"):
                try:
                    return json.loads(s)
                except Exception:
                    s = s[1:-1]
            return [i.strip(" \"'") for i in s.split(",") if i.strip(" \"'")]
        return v

    # Host & Port
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", 8000))

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
