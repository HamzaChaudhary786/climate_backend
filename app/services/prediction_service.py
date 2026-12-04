import logging
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from app.services.model_service import model_service
from app.services.data_service import data_service
from app.schemas.prediction import PredictionRequest, PredictionResult
from app.utils.helpers import DISTRICT_DIVISIONS

logger = logging.getLogger("pacis.prediction_service")

class PredictionService:
    @staticmethod
    def predict_wheat_production(request: PredictionRequest) -> PredictionResult:
        """
        Executes end-to-end prediction preserving the exact 51-feature order
        and preprocessing transformations from the trained GradientBoostingRegressor.
        """
        model = model_service.get_model()
        feature_names = model_service.get_features()
        district = request.district
        year = request.year

        # 1. Retrieve official baseline/historical indicator records for district & year
        baseline = data_service.get_district_features(district, year)
        base_features = baseline["features"]
        hist_actual = base_features.get("historical_actual_1000mt")

        # 2. Resolve feature values: prioritize explicit user overrides, fall back to official baseline
        resolved: Dict[str, float] = {
            "Production_Lag_1": (
                request.production_lag_1
                if request.production_lag_1 is not None
                else base_features["Production_Lag_1"]
            ),
            "Observed_Annual_Mean_Temp_C": (
                request.observed_annual_mean_temp_c
                if request.observed_annual_mean_temp_c is not None
                else base_features["Observed_Annual_Mean_Temp_C"]
            ),
            "Cereal yield (kg per hectare)": (
                request.cereal_yield_kg_per_ha
                if request.cereal_yield_kg_per_ha is not None
                else base_features["Cereal yield (kg per hectare)"]
            ),
            "Fert_Wheat_Nutrient_Tons": (
                request.fert_wheat_nutrient_tons
                if request.fert_wheat_nutrient_tons is not None
                else base_features["Fert_Wheat_Nutrient_Tons"]
            ),
            "Agriculture, forestry, and fishing, value added (% of GDP)": (
                request.agri_forestry_value_added_pct_gdp
                if request.agri_forestry_value_added_pct_gdp is not None
                else base_features["Agriculture, forestry, and fishing, value added (% of GDP)"]
            ),
            "CO2 emissions (kt)": (
                request.co2_emissions_kt
                if request.co2_emissions_kt is not None
                else base_features["CO2 emissions (kt)"]
            ),
            "Livestock_Asses_1000": (
                request.livestock_asses_1000
                if request.livestock_asses_1000 is not None
                else base_features["Livestock_Asses_1000"]
            ),
            "Foreign direct investment, net inflows (% of GDP)": (
                request.fdi_net_inflows_pct_gdp
                if request.fdi_net_inflows_pct_gdp is not None
                else base_features["Foreign direct investment, net inflows (% of GDP)"]
            ),
            "Punjab_Wheat_Area_Index": (
                request.punjab_wheat_area_index
                if request.punjab_wheat_area_index is not None
                else base_features["Punjab_Wheat_Area_Index"]
            ),
            "CO2 intensity (kg per kg of oil equivalent energy use)": (
                request.co2_intensity
                if request.co2_intensity is not None
                else base_features["CO2 intensity (kg per kg of oil equivalent energy use)"]
            ),
            "Fert_Rice_Nutrient_Tons": (
                request.fert_rice_nutrient_tons
                if request.fert_rice_nutrient_tons is not None
                else base_features["Fert_Rice_Nutrient_Tons"]
            ),
            "Punjab_Wheat_Area_Sown_1000Ha": (
                request.punjab_wheat_area_sown_1000ha
                if request.punjab_wheat_area_sown_1000ha is not None
                else base_features["Punjab_Wheat_Area_Sown_1000Ha"]
            ),
            "Electric power consumption (kWh per capita)": (
                request.electric_power_consumption_kwh
                if request.electric_power_consumption_kwh is not None
                else base_features["Electric power consumption (kWh per capita)"]
            ),
            "Electricity production from coal sources (% of total)": (
                request.electricity_coal_pct
                if request.electricity_coal_pct is not None
                else base_features["Electricity production from coal sources (% of total)"]
            ),
            "Livestock_Horses_1000": (
                request.livestock_horses_1000
                if request.livestock_horses_1000 is not None
                else base_features["Livestock_Horses_1000"]
            ),
        }

        # 3. Construct spatial dummy features for the 36 district columns
        # (Attock is the reference category dropped via drop_first=True, so all 36 dummies will be 0)
        target_dummy_col = f"District_{district}"
        for col in feature_names[15:]:
            resolved[col] = 1.0 if col == target_dummy_col else 0.0

        # 4. Format into DataFrame aligned with exact 51 feature order
        input_df = pd.DataFrame([resolved])[feature_names].fillna(0.0)

        # 5. Run prediction
        raw_pred = model.predict(input_df)[0]
        # Wheat production cannot be physically negative
        predicted_prod = max(0.0, float(raw_pred))
        predicted_rounded = round(predicted_prod, 2)
        metric_tons = round(predicted_rounded * 1000.0, 2)

        # 6. Comparative evaluation
        delta = None
        pct_diff = None
        if hist_actual is not None and hist_actual > 0:
            delta = round(predicted_rounded - hist_actual, 2)
            pct_diff = round((delta / hist_actual) * 100.0, 2)

        # 7. Formulate domain explanation
        division = DISTRICT_DIVISIONS.get(district, "Punjab")
        explanation = (
            f"The PACIS Gradient Boosting model predicts a total wheat production of "
            f"{predicted_rounded:,.2f} thousand metric tons ({metric_tons:,.0f} MT) "
            f"for {district} district ({division} Division) in {year}."
        )
        if hist_actual is not None:
            explanation += (
                f" Historically, recorded production for {district} in {year} was "
                f"{hist_actual:,.2f} thousand metric tons "
                f"(prediction deviation: {delta:+,.2f} thousand MT, {pct_diff:+,.2f}%)."
            )
        elif resolved.get("Production_Lag_1", 0) > 0:
            lag = resolved["Production_Lag_1"]
            lag_delta = predicted_rounded - lag
            explanation += (
                f" Relative to the prior season baseline of {lag:,.2f} thousand MT, "
                f"the forecast reflects a shift of {lag_delta:+,.2f} thousand MT."
            )

        # Build clean summary of non-dummy features used
        features_used_summary = {
            k: round(v, 4) if isinstance(v, float) else v
            for k, v in resolved.items()
            if not k.startswith("District_")
        }

        return PredictionResult(
            district=district,
            year=year,
            predicted_production_1000mt=predicted_rounded,
            production_in_metric_tons=metric_tons,
            unit="1000 Metric Tons",
            historical_actual_1000mt=hist_actual,
            comparison_delta_1000mt=delta,
            comparison_pct=pct_diff,
            explanation=explanation,
            features_used=features_used_summary
        )

prediction_service = PredictionService()
