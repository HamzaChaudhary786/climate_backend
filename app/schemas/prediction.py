from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from app.utils.helpers import normalize_district_name

class PredictionRequest(BaseModel):
    district: str = Field(..., description="Punjab district name (e.g., Lahore, Faisalabad, Attock)", example="Lahore")
    year: int = Field(..., ge=2000, le=2050, description="Target year for wheat production prediction", example=2021)
    
    # Optional user overrides for model features (if omitted, populated from historical/baseline records)
    production_lag_1: Optional[float] = Field(None, ge=0, description="District wheat production in previous year (1000 MT)")
    observed_annual_mean_temp_c: Optional[float] = Field(None, description="Observed annual mean temperature (°C)")
    cereal_yield_kg_per_ha: Optional[float] = Field(None, ge=0, description="Cereal yield in kg per hectare")
    fert_wheat_nutrient_tons: Optional[float] = Field(None, ge=0, description="Fertilizer used for wheat (Nutrient Tons)")
    agri_forestry_value_added_pct_gdp: Optional[float] = Field(None, description="Agriculture/Forestry value added (% of GDP)")
    co2_emissions_kt: Optional[float] = Field(None, ge=0, description="CO2 emissions in kilotons")
    livestock_asses_1000: Optional[float] = Field(None, ge=0, description="Asses livestock population in thousands")
    fdi_net_inflows_pct_gdp: Optional[float] = Field(None, description="FDI net inflows (% of GDP)")
    punjab_wheat_area_index: Optional[float] = Field(None, ge=0, description="Punjab wheat area index")
    co2_intensity: Optional[float] = Field(None, ge=0, description="CO2 intensity (kg per kg oil equivalent)")
    fert_rice_nutrient_tons: Optional[float] = Field(None, ge=0, description="Fertilizer used for rice (Nutrient Tons)")
    punjab_wheat_area_sown_1000ha: Optional[float] = Field(None, ge=0, description="Punjab total wheat area sown (1000 Hectares)")
    electric_power_consumption_kwh: Optional[float] = Field(None, ge=0, description="Electric power consumption (kWh per capita)")
    electricity_coal_pct: Optional[float] = Field(None, ge=0, description="Electricity production from coal (% of total)")
    livestock_horses_1000: Optional[float] = Field(None, ge=0, description="Horses livestock population in thousands")

    @field_validator("district")
    def validate_district(cls, v: str) -> str:
        normalized = normalize_district_name(v)
        if not normalized:
            raise ValueError(f"Invalid district '{v}'. Must be one of the 37 official Punjab districts.")
        return normalized

class PredictionResult(BaseModel):
    district: str
    year: int
    predicted_production_1000mt: float
    production_in_metric_tons: float
    unit: str = "1000 Metric Tons"
    historical_actual_1000mt: Optional[float] = None
    comparison_delta_1000mt: Optional[float] = None
    comparison_pct: Optional[float] = None
    explanation: str
    features_used: Dict[str, Any]

class PredictionResponse(BaseModel):
    success: bool = True
    prediction: PredictionResult
    timestamp: str
