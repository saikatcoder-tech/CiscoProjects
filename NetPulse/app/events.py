import logging
from datetime import datetime, timezone
from uuid import UUID

from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository

logger = logging.getLogger(__name__)


def publish_device_created(device: DeviceResponse) -> None:
    logger.info("device.created", extra={"device_id": str(device.device_id)})


def create_offline_alert(repository: InMemoryDeviceRepository, device_id: UUID) -> None:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} went offline.",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)
