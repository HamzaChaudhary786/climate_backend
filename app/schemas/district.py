from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class DistrictInfo(BaseModel):
    name: str = Field(..., description="Canonical district name")
    division: str = Field(..., description="Administrative division")
    available_years_count: int = Field(..., description="Number of historical years available")
    first_year: int
    latest_year: int
    latest_production_1000mt: Optional[float] = None
    mean_production_1000mt: Optional[float] = None
    max_production_1000mt: Optional[float] = None
    min_production_1000mt: Optional[float] = None

class DistrictsListResponse(BaseModel):
    success: bool = True
    total_districts: int
    districts: List[DistrictInfo]

class DistrictFeatureDetail(BaseModel):
    success: bool = True
    district: str
    year: int
    is_historical: bool
    features: Dict[str, Any]
