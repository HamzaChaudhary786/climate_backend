from fastapi import APIRouter, HTTPException, Query, status
from app.services.data_service import data_service
from app.schemas.district import DistrictsListResponse, DistrictFeatureDetail, DistrictInfo
from app.utils.helpers import normalize_district_name

router = APIRouter(prefix="/districts", tags=["Districts"])

@router.get("", response_model=DistrictsListResponse)
def get_districts():
    """
    Returns the list of 37 Punjab districts with administrative division and historical production stats.
    """
    summaries = data_service.get_all_districts_summary()
    return DistrictsListResponse(
        success=True,
        total_districts=len(summaries),
        districts=[DistrictInfo(**s) for s in summaries]
    )

@router.get("/{district_name}")
def get_district_by_name(district_name: str):
    """
    Returns metadata and historical metrics for a specific Punjab district.
    """
    norm = normalize_district_name(district_name)
    if not norm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District '{district_name}' not found. Please specify one of Punjab's 37 official districts."
        )
    summary = data_service.get_district_summary(norm)
    if not summary:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="District data not found.")
    return {"success": True, "district": summary}

@router.get("/{district_name}/features", response_model=DistrictFeatureDetail)
def get_district_features(
    district_name: str,
    year: int = Query(..., description="Target year for feature retrieval (e.g., 2016, 2020, 2021)")
):
    """
    Retrieves official baseline or historical feature values for a district and year.
    Used by the frontend to pre-fill model input fields with verified data.
    """
    norm = normalize_district_name(district_name)
    if not norm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"District '{district_name}' not found in official Punjab records."
        )

    try:
        data = data_service.get_district_features(norm, year)
        return DistrictFeatureDetail(
            success=True,
            district=data["district"],
            year=data["year"],
            is_historical=data["is_historical"],
            features=data["features"]
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
