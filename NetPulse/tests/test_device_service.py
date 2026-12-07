from ipaddress import IPv4Address
from uuid import UUID, uuid4

import pytest

from app import events
from app.models import DeviceCreate, DeviceStatus
from app.repositories.contracts import DeviceRepository
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services import device_service
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def device_data(name: str, status: DeviceStatus = "online") -> DeviceCreate:
    return DeviceCreate(
        name=name,
        device_type="switch",
        ip_address=IPv4Address("192.0.2.1"),
        status=status,
    )


def test_register_stores_and_returns_device(service: DeviceService) -> None:
    data = device_data("switch-01")
    device = service.register(data)

    assert isinstance(device.device_id, UUID)
    assert device.model_dump(exclude={"device_id"}) == data.model_dump()
    assert service.get(device.device_id) == device
    assert service.list() == [device]


def test_empty_device_summary(service: DeviceService) -> None:
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_device_summary_counts_statuses_and_sorts_unique_types(
    service: DeviceService,
) -> None:
    service.register(device_data("switch-01"))
    service.register(
        DeviceCreate(
            name="router-01",
            device_type="router",
            ip_address=IPv4Address("192.0.2.2"),
            status="offline",
        )
    )
    service.register(device_data("switch-02"))

    assert service.get_device_summary().model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_register_rejects_duplicate_id_without_overwriting(
    service: DeviceService, monkeypatch: pytest.MonkeyPatch
) -> None:
    device_id = uuid4()
    monkeypatch.setattr(device_service, "uuid4", lambda: device_id)
    original = service.register(device_data("switch-01"))

    with pytest.raises(DeviceAlreadyExistsError, match=str(device_id)):
        service.register(device_data("switch-02"))

    assert service.list() == [original]


def test_get_and_update_reject_missing_device(service: DeviceService) -> None:
    device_id = uuid4()

    with pytest.raises(DeviceNotFoundError, match=str(device_id)):
        service.get_device(device_id)
    with pytest.raises(DeviceNotFoundError, match=str(device_id)):
        service.update_status(device_id, "offline")


def test_initial_offline_registration_creates_no_alert(service: DeviceService) -> None:
    device = service.register(device_data("switch-01", "offline"))

    assert service.get(device.device_id).status == "offline"
    assert service.list_alerts() == []


def test_online_to_offline_creates_one_alert(service: DeviceService) -> None:
    device = service.register(device_data("switch-01"))
    assert service.list_alerts() == []

    updated = service.update_status(device.device_id, "offline")

    assert updated.status == "offline"
    assert [alert.device_id for alert in service.list_alerts()] == [device.device_id]


def test_repeated_offline_update_does_not_create_another_alert(service: DeviceService) -> None:
    device = service.register(device_data("switch-01"))
    service.update_status(device.device_id, "offline")
    alerts = service.list_alerts()
    assert len(alerts) == 1

    service.update_status(device.device_id, "offline")

    assert service.list_alerts() == alerts


def test_offline_hook_runs_only_after_stored_transition(
    service: DeviceService, repository: InMemoryDeviceRepository, monkeypatch: pytest.MonkeyPatch
) -> None:
    alerted_ids: list[UUID] = []

    def record_alert(repo: DeviceRepository, device_id: UUID) -> None:
        assert repo is repository
        stored = repo.get_device(device_id)
        assert stored is not None and stored.status == "offline"
        alerted_ids.append(device_id)

    monkeypatch.setattr(events, "create_offline_alert", record_alert)
    device = service.register(device_data("switch-01", "offline"))
    service.update_status(device.device_id, "offline")
    service.update_status(device.device_id, "online")
    assert alerted_ids == []

    updated = service.update_status(device.device_id, "offline")
    service.update_status(device.device_id, "offline")

    assert updated.status == "offline"
    assert service.get(device.device_id) == updated
    assert alerted_ids == [device.device_id]
