import logging
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from app.config import settings
from app.utils.helpers import PUNJAB_DISTRICTS, DISTRICT_DIVISIONS, normalize_district_name

logger = logging.getLogger("pacis.data_service")

class DataService:
    _instance: Optional["DataService"] = None

    def __init__(self):
        self.raw_df: Optional[pd.DataFrame] = None
        self.annual_df: Optional[pd.DataFrame] = None
        self.districts: List[str] = PUNJAB_DISTRICTS
        self.years: List[int] = []
        self.is_ready: bool = False

    @classmethod
    def get_instance(cls) -> "DataService":
        if cls._instance is None:
            cls._instance = DataService()
        return cls._instance

    def load_data(self) -> None:
        """Loads master dataset and builds pre-aggregated tables."""
        try:
            logger.info(f"Loading PACIS master dataset from: {settings.DATA_PATH}")
            if not settings.DATA_PATH.exists():
                raise FileNotFoundError(f"Data file not found at {settings.DATA_PATH}")

            df = pd.read_csv(settings.DATA_PATH)
            self.raw_df = df

            # Clean and build annual aggregated dataset matching notebook logic
            df_clean = df.dropna(subset=["District_Wheat_Production_1000MT"]).copy()
            
            # Annual aggregation
            annual = df_clean.groupby(["District", "Year"]).agg({
                col: "mean" if df_clean[col].dtype in ["float64", "int64"] else "first"
                for col in df_clean.columns if col not in ["District", "Year"]
            }).reset_index()

            # Compute Production_Lag_1 identically to training pipeline
            annual = annual.sort_values(by=["District", "Year"]).copy()
            annual["Production_Lag_1"] = annual.groupby("District")["District_Wheat_Production_1000MT"].shift(1)

            # Ensure division is mapped properly
            if "Division" not in annual.columns or annual["Division"].isnull().any():
                annual["Division"] = annual["District"].map(DISTRICT_DIVISIONS).fillna("Punjab")

            self.annual_df = annual
            self.years = sorted(annual["Year"].unique().tolist())
            self.is_ready = True

            logger.info(f"DataService loaded {len(df)} raw rows, {len(annual)} annual district records across years {self.years[0]}-{self.years[-1]}.")
        except Exception as e:
            self.is_ready = False
            logger.error(f"Error loading master dataset: {e}", exc_info=True)
            raise

    def get_district_summary(self, district: str) -> Optional[Dict[str, Any]]:
        """Returns summary metrics for a single district."""
        norm_name = normalize_district_name(district)
        if not norm_name or self.annual_df is None:
            return None

        sub = self.annual_df[self.annual_df["District"] == norm_name]
        if sub.empty:
            return None

        latest_rec = sub.iloc[-1]
        mean_prod = sub["District_Wheat_Production_1000MT"].mean()
        max_prod = sub["District_Wheat_Production_1000MT"].max()
        min_prod = sub["District_Wheat_Production_1000MT"].min()

        return {
            "name": norm_name,
            "division": DISTRICT_DIVISIONS.get(norm_name, "Punjab"),
            "available_years_count": len(sub),
            "first_year": int(sub["Year"].min()),
            "latest_year": int(sub["Year"].max()),
            "latest_production_1000mt": round(float(latest_rec["District_Wheat_Production_1000MT"]), 2) if pd.notnull(latest_rec["District_Wheat_Production_1000MT"]) else None,
            "mean_production_1000mt": round(float(mean_prod), 2) if pd.notnull(mean_prod) else None,
            "max_production_1000mt": round(float(max_prod), 2) if pd.notnull(max_prod) else None,
            "min_production_1000mt": round(float(min_prod), 2) if pd.notnull(min_prod) else None,
        }

    def get_all_districts_summary(self) -> List[Dict[str, Any]]:
        """Returns summaries for all 37 districts."""
        results = []
        for d in self.districts:
            summ = self.get_district_summary(d)
            if summ:
                results.append(summ)
        return results

    def get_district_features(self, district: str, year: int) -> Dict[str, Any]:
        """
        Retrieves real indicators for a given district & year.
        If year is future or missing, uses the latest known year's indicators as the baseline,
        with Production_Lag_1 set to the district's most recent known production.
        """
        norm_name = normalize_district_name(district)
        if not norm_name:
            raise ValueError(f"Unknown district: {district}")

        sub = self.annual_df[self.annual_df["District"] == norm_name]
        if sub.empty:
            raise ValueError(f"No records found for district: {district}")

        exact_match = sub[sub["Year"] == year]
        is_historical = not exact_match.empty

        if is_historical:
            row = exact_match.iloc[0]
            prod_actual = row["District_Wheat_Production_1000MT"]
            lag_val = row["Production_Lag_1"]
            # If lag is null (e.g. earliest year 2008), fallback to actual or nearest
            if pd.isnull(lag_val):
                lag_val = float(prod_actual) if pd.notnull(prod_actual) else 0.0
        else:
            # Baseline from latest available year
            latest_row = sub.sort_values(by="Year").iloc[-1]
            row = latest_row
            prod_actual = None
            lag_val = float(latest_row["District_Wheat_Production_1000MT"]) if pd.notnull(latest_row["District_Wheat_Production_1000MT"]) else 0.0

        def get_val(col_name: str) -> float:
            if col_name in row and pd.notnull(row[col_name]):
                return float(row[col_name])
            return 0.0

        features = {
            "Production_Lag_1": float(lag_val),
            "Observed_Annual_Mean_Temp_C": get_val("Observed_Annual_Mean_Temp_C"),
            "Cereal yield (kg per hectare)": get_val("Cereal yield (kg per hectare)"),
            "Fert_Wheat_Nutrient_Tons": get_val("Fert_Wheat_Nutrient_Tons"),
            "Agriculture, forestry, and fishing, value added (% of GDP)": get_val("Agriculture, forestry, and fishing, value added (% of GDP)"),
            "CO2 emissions (kt)": get_val("CO2 emissions (kt)"),
            "Livestock_Asses_1000": get_val("Livestock_Asses_1000"),
            "Foreign direct investment, net inflows (% of GDP)": get_val("Foreign direct investment, net inflows (% of GDP)"),
            "Punjab_Wheat_Area_Index": get_val("Punjab_Wheat_Area_Index"),
            "CO2 intensity (kg per kg of oil equivalent energy use)": get_val("CO2 intensity (kg per kg of oil equivalent energy use)"),
            "Fert_Rice_Nutrient_Tons": get_val("Fert_Rice_Nutrient_Tons"),
            "Punjab_Wheat_Area_Sown_1000Ha": get_val("Punjab_Wheat_Area_Sown_1000Ha"),
            "Electric power consumption (kWh per capita)": get_val("Electric power consumption (kWh per capita)"),
            "Electricity production from coal sources (% of total)": get_val("Electricity production from coal sources (% of total)"),
            "Livestock_Horses_1000": get_val("Livestock_Horses_1000"),
            "historical_actual_1000mt": float(prod_actual) if (prod_actual is not None and pd.notnull(prod_actual)) else None
        }

        return {
            "district": norm_name,
            "year": year,
            "is_historical": is_historical,
            "features": features
        }

    def get_overview_metrics(self) -> Dict[str, Any]:
        """Calculates system-wide aggregate metrics for the dashboard."""
        if self.annual_df is None or self.annual_df.empty:
            return {}

        total_prod = float(self.annual_df["District_Wheat_Production_1000MT"].sum())
        avg_district_prod = float(self.annual_df["District_Wheat_Production_1000MT"].mean())

        # District-level overall means
        dist_means = self.annual_df.groupby("District")["District_Wheat_Production_1000MT"].mean()
        highest_dist = dist_means.idxmax()
        highest_val = float(dist_means.max())
        lowest_dist = dist_means.idxmin()
        lowest_val = float(dist_means.min())

        latest_yr = int(self.annual_df["Year"].max())
        latest_sub = self.annual_df[self.annual_df["Year"] == latest_yr]
        latest_total = float(latest_sub["District_Wheat_Production_1000MT"].sum())

        return {
            "total_districts": len(self.districts),
            "historical_years_range": [int(self.annual_df["Year"].min()), int(latest_yr)],
            "total_historical_records": len(self.annual_df),
            "all_time_total_production_1000mt": round(total_prod, 2),
            "all_time_avg_district_production_1000mt": round(avg_district_prod, 2),
            "highest_producing_district": {
                "district": highest_dist,
                "division": DISTRICT_DIVISIONS.get(highest_dist, "Punjab"),
                "mean_production_1000mt": round(highest_val, 2)
            },
            "lowest_producing_district": {
                "district": lowest_dist,
                "division": DISTRICT_DIVISIONS.get(lowest_dist, "Punjab"),
                "mean_production_1000mt": round(lowest_val, 2)
            },
            "latest_provincial_total_1000mt": round(latest_total, 2),
            "latest_year": latest_yr
        }

    def get_production_analytics(self) -> Dict[str, Any]:
        """Calculates production trends, district rankings, and division breakdown."""
        if self.annual_df is None:
            return {}

        # Year-by-year total production
        yearly = self.annual_df.groupby("Year")["District_Wheat_Production_1000MT"].agg(["sum", "mean", "count"]).reset_index()
        total_by_year = [
            {
                "year": int(r["Year"]),
                "total_production_1000mt": round(float(r["sum"]), 2),
                "avg_production_1000mt": round(float(r["mean"]), 2),
                "reporting_districts": int(r["count"])
            }
            for _, r in yearly.iterrows()
        ]

        # District rankings based on all-time average
        dist_ranks = self.annual_df.groupby("District").agg({
            "District_Wheat_Production_1000MT": ["mean", "max", "min", "last"],
            "Division": "first"
        }).reset_index()
        dist_ranks.columns = ["district", "avg_production", "max_production", "min_production", "latest_production", "division"]
        dist_ranks = dist_ranks.sort_values(by="avg_production", ascending=False).reset_index(drop=True)
        dist_ranks["rank"] = dist_ranks.index + 1

        rankings = [
            {
                "rank": int(r["rank"]),
                "district": r["district"],
                "division": r["division"],
                "avg_production_1000mt": round(float(r["avg_production"]), 2),
                "latest_production_1000mt": round(float(r["latest_production"]), 2),
                "max_production_1000mt": round(float(r["max_production"]), 2),
                "min_production_1000mt": round(float(r["min_production"]), 2)
            }
            for _, r in dist_ranks.iterrows()
        ]

        # Division-level breakdown
        div_ranks = self.annual_df.groupby("Division").agg({
            "District_Wheat_Production_1000MT": ["sum", "mean"],
            "District": "nunique"
        }).reset_index()
        div_ranks.columns = ["division", "total_production", "avg_production", "districts_count"]
        div_ranks = div_ranks.sort_values(by="total_production", ascending=False)

        divisions = [
            {
                "division": r["division"],
                "total_production_1000mt": round(float(r["total_production"]), 2),
                "avg_district_production_1000mt": round(float(r["avg_production"]), 2),
                "districts_count": int(r["districts_count"])
            }
            for _, r in div_ranks.iterrows()
        ]

        return {
            "years": self.years,
            "total_by_year": total_by_year,
            "district_rankings": rankings,
            "division_breakdown": divisions
        }

    def get_climate_analytics(self) -> Dict[str, Any]:
        """
        Calculates shared monthly and annual climate indicators across Punjab.
        Reflects documented data limitation (shared provincial climate indicators across 108 year-month groups).
        """
        if self.raw_df is None:
            return {}

        monthly_unique = self.raw_df.groupby(["Year", "Month"]).agg({
            "Rainfall_MM": "first",
            "Temperature_C": "first",
            "Month_Name": "first"
        }).reset_index()

        # Annual climate (sum rainfall, mean temp for years with valid data)
        annual_climate = []
        for yr, group in monthly_unique.groupby("Year"):
            temp_mean = group["Temperature_C"].mean()
            rain_sum = group["Rainfall_MM"].sum()
            # Only include years with valid positive rain/temp
            if pd.notnull(temp_mean) and rain_sum > 0:
                annual_climate.append({
                    "year": int(yr),
                    "annual_rainfall_mm": round(float(rain_sum), 2),
                    "mean_temperature_c": round(float(temp_mean), 2)
                })

        # Monthly climatology (averages across months 1-12)
        valid_months = monthly_unique.dropna(subset=["Temperature_C"])
        monthly_avg = valid_months.groupby("Month").agg({
            "Rainfall_MM": "mean",
            "Temperature_C": "mean",
            "Month_Name": "first"
        }).reset_index()

        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        monthly_trends = [
            {
                "month_num": int(r["Month"]),
                "month_name": month_names[int(r["Month"]) - 1] if 1 <= int(r["Month"]) <= 12 else str(r["Month_Name"]),
                "avg_rainfall_mm": round(float(r["Rainfall_MM"]), 2),
                "avg_temperature_c": round(float(r["Temperature_C"]), 2)
            }
            for _, r in monthly_avg.iterrows()
        ]

        rain_vals = [a["annual_rainfall_mm"] for a in annual_climate]
        temp_vals = [a["mean_temperature_c"] for a in annual_climate]

        return {
            "data_limitation_notice": (
                "Important Technical Context: Rainfall_MM and Temperature_C in the dataset reflect shared "
                "provincial climate indicators across 108 year-month groups (2008–2016), without district-level spatial differentiation."
            ),
            "annual_climate_trends": annual_climate,
            "monthly_climate_averages": monthly_trends,
            "temperature_summary": {
                "min_recorded_annual_c": min(temp_vals) if temp_vals else 0.0,
                "max_recorded_annual_c": max(temp_vals) if temp_vals else 0.0,
                "overall_mean_c": round(float(np.mean(temp_vals)), 2) if temp_vals else 0.0
            },
            "rainfall_summary": {
                "min_recorded_annual_mm": min(rain_vals) if rain_vals else 0.0,
                "max_recorded_annual_mm": max(rain_vals) if rain_vals else 0.0,
                "overall_mean_mm": round(float(np.mean(rain_vals)), 2) if rain_vals else 0.0
            }
        }

    def get_historical_records(
        self,
        district: Optional[str] = None,
        year: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """Provides filtered, searchable, paginated historical records."""
        if self.annual_df is None:
            return {"total_records": 0, "page": page, "page_size": page_size, "total_pages": 0, "records": []}

        sub = self.annual_df.copy()

        if district:
            norm_name = normalize_district_name(district)
            if norm_name:
                sub = sub[sub["District"] == norm_name]

        if year:
            sub = sub[sub["Year"] == year]

        if search:
            s = search.lower().strip()
            sub = sub[
                sub["District"].str.lower().str.contains(s, na=False) |
                sub["Division"].str.lower().str.contains(s, na=False)
            ]

        # Sort by Year desc, District asc
        sub = sub.sort_values(by=["Year", "District"], ascending=[False, True])
        total_records = len(sub)
        total_pages = max(1, int(np.ceil(total_records / page_size)))
        page = max(1, min(page, total_pages))

        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_df = sub.iloc[start_idx:end_idx]

        records = []
        for _, r in page_df.iterrows():
            records.append({
                "district": r["District"],
                "division": r.get("Division", DISTRICT_DIVISIONS.get(r["District"], "Punjab")),
                "year": int(r["Year"]),
                "production_1000mt": round(float(r["District_Wheat_Production_1000MT"]), 2) if pd.notnull(r["District_Wheat_Production_1000MT"]) else None,
                "annual_mean_temp_c": round(float(r["Observed_Annual_Mean_Temp_C"]), 2) if "Observed_Annual_Mean_Temp_C" in r and pd.notnull(r["Observed_Annual_Mean_Temp_C"]) else None,
                "annual_rainfall_mm": round(float(r["Annual_Rainfall_MM"]), 2) if "Annual_Rainfall_MM" in r and pd.notnull(r["Annual_Rainfall_MM"]) else None,
                "fert_wheat_nutrient_tons": round(float(r["Fert_Wheat_Nutrient_Tons"]), 2) if "Fert_Wheat_Nutrient_Tons" in r and pd.notnull(r["Fert_Wheat_Nutrient_Tons"]) else None,
                "wheat_area_sown_1000ha": round(float(r["Punjab_Wheat_Area_Sown_1000Ha"]), 2) if "Punjab_Wheat_Area_Sown_1000Ha" in r and pd.notnull(r["Punjab_Wheat_Area_Sown_1000Ha"]) else None
            })

        return {
            "total_records": total_records,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "districts": self.districts,
            "years": self.years,
            "records": records
        }

data_service = DataService.get_instance()
