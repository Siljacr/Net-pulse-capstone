from fastapi import APIRouter, Depends

from app.db.database import Session, get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.analytics_repository import AnalyticsRepository

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceAnalyticsResponse:
    return AnalyticsRepository(session).get_device_analytics()
