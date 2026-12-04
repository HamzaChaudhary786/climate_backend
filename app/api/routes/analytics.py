from typing import Optional
from fastapi import APIRouter, Query, status
from app.services.data_service import data_service
from app.schemas.analytics import (
    OverviewResponse,
    ProductionAnalyticsResponse,
    ClimateAnalyticsResponse,
    HistoricalDataResponse
)

router = APIRouter(tags=["Analytics & Historical Data"])

@router.get("/analytics/overview", response_model=OverviewResponse)
def get_analytics_overview():
    """
    Returns high-level aggregate metrics across Punjab: total production, top producing districts,
    historical year span, and latest provincial wheat output.
    """
    metrics = data_service.get_overview_metrics()
    return OverviewResponse(success=True, data=metrics)

@router.get("/analytics/production", response_model=ProductionAnalyticsResponse)
def get_production_analytics():
    """
    Returns time series trends, district production rankings, and administrative division breakdowns.
    """
    analytics = data_service.get_production_analytics()
    return ProductionAnalyticsResponse(
        success=True,
        years=analytics["years"],
        total_by_year=analytics["total_by_year"],
        district_rankings=analytics["district_rankings"],
        division_breakdown=analytics["division_breakdown"]
    )

@router.get("/analytics/climate", response_model=ClimateAnalyticsResponse)
def get_climate_analytics():
    """
    Returns Punjab shared climate trends (Rainfall and Temperature) across 108 year-month groups,
    monthly climatology, and data limitation notices.
    """
    climate = data_service.get_climate_analytics()
    return ClimateAnalyticsResponse(
        success=True,
        data_limitation_notice=climate["data_limitation_notice"],
        annual_climate_trends=climate["annual_climate_trends"],
        monthly_climate_averages=climate["monthly_climate_averages"],
        temperature_summary=climate["temperature_summary"],
        rainfall_summary=climate["rainfall_summary"]
    )

@router.get("/historical", response_model=HistoricalDataResponse)
def get_historical_records(
    district: Optional[str] = Query(None, description="Filter by district name"),
    year: Optional[int] = Query(None, description="Filter by year (2008-2020)"),
    search: Optional[str] = Query(None, description="Search keyword for district or division"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=1000, description="Records per page")
):
    """
    Provides searchable and paginated historical agricultural records for Punjab districts.
    """
    records_data = data_service.get_historical_records(
        district=district,
        year=year,
        search=search,
        page=page,
        page_size=page_size
    )
    return HistoricalDataResponse(
        success=True,
        total_records=records_data["total_records"],
        page=records_data["page"],
        page_size=records_data["page_size"],
        total_pages=records_data["total_pages"],
        districts=records_data["districts"],
        years=records_data["years"],
        records=records_data["records"]
    )
