import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pytest import LogCaptureFixture

from app.main import create_app
from app.models import DeviceCreate, StatusUpdate
from app.services import device_service


def test_openapi_documents_valid_examples_and_device_errors() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/openapi.json")
        assert response.status_code == 200
    schema = response.json()
    models = schema["components"]["schemas"]
    assert DeviceCreate.model_validate(models["DeviceCreate"]["examples"][0]).name == "switch-01"
    assert StatusUpdate.model_validate(models["StatusUpdate"]["examples"][0]).status == "offline"
    assert "examples" not in models["DeviceResponse"]
    assert "detail" in models["ErrorResponse"]["required"]

    for method, path, success, error in (
        ("post", "/devices", "201", "409"),
        ("get", "/devices/{device_id}", "200", "404"),
        ("patch", "/devices/{device_id}/status", "200", "404"),
    ):
        responses = schema["paths"][path][method]["responses"]
        assert success in responses
        assert responses[error]["content"]["application/json"]["schema"] == {
            "$ref": "#/components/schemas/ErrorResponse"
        }


@pytest.mark.parametrize(
    ("status_fields", "expected_status"),
    [({}, "online"), ({"status": "offline"}, "offline")],
)
def test_create_device_lists_it_and_emits_event(
    caplog: LogCaptureFixture, status_fields: dict[str, str], expected_status: str
) -> None:
    caplog.set_level(logging.INFO, logger="app.events")
    with TestClient(create_app()) as client:
        assert client.get("/devices").json() == []

        response = client.post(
            "/devices",
            json={
                "name": " switch-01 ",
                "device_type": "switch",
                "ip_address": "192.0.2.1",
                **status_fields,
            },
        )
        assert response.status_code == 201
        device = response.json()
        assert device == {
            "device_id": str(UUID(device["device_id"])),
            "name": "switch-01",
            "device_type": "switch",
            "ip_address": "192.0.2.1",
            "status": expected_status,
        }
        assert client.get("/devices").json() == [device]

    assert [record.message for record in caplog.records if record.name == "app.events"] == [
        "device.created"
    ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", " "),
        ("device_type", "laptop"),
        ("ip_address", "192.0.2.256"),
        ("ip_address", "2001:db8::1"),
        ("status", "unknown"),
    ],
)
def test_invalid_fields_do_not_create_device(field: str, value: str) -> None:
    payload = {"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"}
    payload[field] = value
    with TestClient(create_app()) as client:
        response = client.post("/devices", json=payload)
        assert response.status_code == 422
        assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
        assert client.get("/devices").json() == []


def test_get_and_update_device_share_registered_state() -> None:
    with TestClient(create_app()) as client:
        created = client.post(
            "/devices",
            json={
                "name": "switch-01",
                "device_type": "switch",
                "ip_address": "192.0.2.1",
                "status": "offline",
            },
        )
        assert created.status_code == 201
        device = created.json()
        path = f"/devices/{device['device_id']}"

        fetched = client.get(path)
        assert fetched.status_code == 200
        assert fetched.json() == device

        updated = client.patch(f"{path}/status", json={"status": "online"})
        assert updated.status_code == 200
        assert updated.json() == {**device, "status": "online"}
        assert client.get(path).json() == updated.json()
        assert client.get("/devices").json() == [updated.json()]


def test_missing_device_returns_not_found() -> None:
    path = f"/devices/{uuid4()}"
    with TestClient(create_app()) as client:
        assert client.get(path).status_code == 404
        assert client.patch(f"{path}/status", json={"status": "online"}).status_code == 404


def test_duplicate_device_id_returns_conflict(monkeypatch: pytest.MonkeyPatch) -> None:
    device_id = uuid4()
    monkeypatch.setattr(device_service, "uuid4", lambda: device_id)
    payload = {"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"}
    with TestClient(create_app()) as client:
        assert client.post("/devices", json=payload).status_code == 201
        assert client.post("/devices", json=payload).status_code == 409


def test_health_returns_ok() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(("initial_status", "expected_count"), [("online", 1), ("offline", 0)])
def test_alerts_are_saved_only_on_online_to_offline_transition(
    initial_status: str, expected_count: int
) -> None:
    with TestClient(create_app()) as client:
        created = client.post(
            "/devices",
            json={
                "name": "switch-01",
                "device_type": "switch",
                "ip_address": "192.0.2.1",
                "status": initial_status,
            },
        )
        assert created.status_code == 201
        device_id = created.json()["device_id"]
        path = f"/devices/{device_id}/status"
        assert client.get("/alerts").json() == []

        before = datetime.now(timezone.utc)
        assert client.patch(path, json={"status": "offline"}).status_code == 200
        response = client.get("/alerts")
        assert response.status_code == 200
        alerts = response.json()
        assert len(alerts) == expected_count
        if alerts:
            alert = alerts[0]
            assert alert["device_id"] == device_id
            assert "offline" in alert["message"].lower()
            timestamp = datetime.fromisoformat(alert["timestamp"])
            assert timestamp.utcoffset() == timedelta(0)
            assert before <= timestamp <= datetime.now(timezone.utc)

        assert client.patch(path, json={"status": "offline"}).status_code == 200
        assert client.get("/alerts").json() == alerts
