from datetime import datetime, timezone
from ipaddress import IPv4Address
from uuid import uuid4

from app.models import AlertResponse, DeviceResponse
from app.repositories.device_repository import InMemoryDeviceRepository


def test_device_status_update_preserves_prior_snapshot() -> None:
    repository = InMemoryDeviceRepository()
    device = DeviceResponse(
        device_id=uuid4(),
        name="switch-01",
        device_type="switch",
        ip_address=IPv4Address("192.0.2.1"),
    )
    repository.add_device(device)

    snapshot = repository.get_device(device.device_id)
    assert snapshot is not None
    assert snapshot == device and snapshot is not device
    assert repository.list_devices() == [device]

    updated = repository.update_status(device.device_id, "offline")
    assert updated is not None and updated.status == "offline"
    assert snapshot.status == "online"
    assert repository.get_device(device.device_id) == updated
    assert repository.list_devices() == [updated]

    missing_id = uuid4()
    assert repository.get_device(missing_id) is None
    assert repository.update_status(missing_id, "offline") is None
    assert repository.list_devices() == [updated]
    assert InMemoryDeviceRepository().list_devices() == []


def test_alert_storage_is_isolated_from_callers_and_other_repositories() -> None:
    repository = InMemoryDeviceRepository()
    alert = AlertResponse(
        device_id=uuid4(),
        message="Device is offline",
        timestamp=datetime.now(timezone.utc),
    )
    repository.save_alert(alert)

    alert.message = "Modified input"
    snapshot = repository.list_alerts()
    assert [saved.message for saved in snapshot] == ["Device is offline"]

    snapshot[0].message = "Modified output"
    snapshot.clear()
    assert [saved.message for saved in repository.list_alerts()] == ["Device is offline"]
    assert InMemoryDeviceRepository().list_alerts() == []
