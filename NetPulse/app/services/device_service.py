from uuid import UUID, uuid4

import structlog

from app import events
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger(__name__)
DEFAULT_PAGE_SIZE = 10


class DeviceAlreadyExistsError(ValueError):
    def __init__(self, device_id: UUID) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} already exists")


class DeviceNotFoundError(LookupError):
    def __init__(self, device_id: UUID) -> None:
        self.device_id = device_id
        super().__init__(f"Device {device_id} not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def list(
        self,
        *,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        name_query = search.casefold() if search is not None else None
        devices = [
            device
            for device in self._repository.list_devices()
            if (status is None or device.status == status)
            and (device_type is None or device.device_type == device_type)
            and (name_query is None or name_query in device.name.casefold())
        ]
        if limit is None and offset is None:
            return devices
        devices.sort(key=lambda device: device.device_id)
        start = offset if offset is not None else 0
        page_size = limit if limit is not None else DEFAULT_PAGE_SIZE
        return devices[start : start + page_size]

    def get_device_summary(self) -> DeviceSummaryResponse:
        devices = self._repository.list_devices()
        status_counts: dict[DeviceStatus, int] = {"online": 0, "offline": 0}
        device_types: set[str] = set()
        for device in devices:
            status_counts[device.status] += 1
            device_types.add(device.device_type)

        return DeviceSummaryResponse(
            total_devices=len(devices),
            online_count=status_counts["online"],
            offline_count=status_counts["offline"],
            device_types=sorted(device_types),
        )

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def register(self, data: DeviceCreate) -> DeviceResponse:
        device_id = uuid4()
        if self._repository.get_device(device_id) is not None:
            raise DeviceAlreadyExistsError(device_id)

        device = DeviceResponse(
            device_id=device_id,
            name=data.name,
            device_type=data.device_type,
            ip_address=data.ip_address,
            status=data.status,
        )
        self._repository.add_device(device)
        events.publish_device_created(device)
        return device

    def get_device(self, device_id: UUID) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    get = get_device

    def update_status(self, device_id: UUID, status: DeviceStatus) -> DeviceResponse:
        previous = self.get_device(device_id)
        updated = self._repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(device_id)
        if previous.status != updated.status:
            logger.info("device_status_changed", device_id=str(device_id))
        if previous.status == "online" and updated.status == "offline":
            events.create_offline_alert(self._repository, device_id)
        return updated
