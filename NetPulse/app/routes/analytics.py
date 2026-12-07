from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models import DeviceAnalyticsResponse
from app.repositories.analytics_repository import AnalyticsRepository

router = APIRouter(tags=["analytics"])


@router.get("/analytics/devices")
def get_device_analytics(
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> DeviceAnalyticsResponse:
    return AnalyticsRepository(session).get_device_analytics()
