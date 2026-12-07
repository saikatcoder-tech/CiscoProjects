from datetime import datetime, timezone
from uuid import UUID

import structlog

from app.models import AlertResponse, DeviceResponse
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)


def publish_device_created(device: DeviceResponse) -> None:
    logger.info("device_registered", device_id=str(device.device_id))


def create_offline_alert(repository: DeviceRepository, device_id: UUID) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)
    logger.info("offline_alert_created", device_id=str(device_id))
