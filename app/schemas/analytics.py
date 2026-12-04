from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class OverviewMetrics(BaseModel):
    total_districts: int
    historical_years_range: List[int]
    total_historical_records: int
    all_time_total_production_1000mt: float
    all_time_avg_district_production_1000mt: float
    highest_producing_district: Dict[str, Any]
    lowest_producing_district: Dict[str, Any]
    latest_provincial_total_1000mt: float
    latest_year: int

class OverviewResponse(BaseModel):
    success: bool = True
    data: OverviewMetrics

class DistrictAnnualProduction(BaseModel):
    district: str
    year: int
    production_1000mt: float

class ProductionAnalyticsResponse(BaseModel):
    success: bool = True
    years: List[int]
    total_by_year: List[Dict[str, Any]]
    district_rankings: List[Dict[str, Any]]
    division_breakdown: List[Dict[str, Any]]

class ClimateAnalyticsResponse(BaseModel):
    success: bool = True
    data_limitation_notice: str
    annual_climate_trends: List[Dict[str, Any]]
    monthly_climate_averages: List[Dict[str, Any]]
    temperature_summary: Dict[str, Any]
    rainfall_summary: Dict[str, Any]

class HistoricalRecord(BaseModel):
    district: str
    division: str
    year: int
    production_1000mt: Optional[float] = None
    annual_mean_temp_c: Optional[float] = None
    annual_rainfall_mm: Optional[float] = None
    fert_wheat_nutrient_tons: Optional[float] = None
    wheat_area_sown_1000ha: Optional[float] = None

class HistoricalDataResponse(BaseModel):
    success: bool = True
    total_records: int
    page: int
    page_size: int
    total_pages: int
    districts: List[str]
    years: List[int]
    records: List[HistoricalRecord]
