from uuid import UUID, uuid4

from app import events
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummaryResponse,
)
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(ValueError):
    pass


class DeviceNotFoundError(LookupError):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def list(self) -> list[DeviceResponse]:
        return self._repository.list_devices()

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
            raise DeviceAlreadyExistsError(f"Device {device_id} already exists")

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
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    get = get_device

    def update_status(self, device_id: UUID, status: DeviceStatus) -> DeviceResponse:
        previous = self.get_device(device_id)
        updated = self._repository.update_status(device_id, status)
        if updated is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        if previous.status == "online" and updated.status == "offline":
            events.create_offline_alert(self._repository, device_id)
        return updated
