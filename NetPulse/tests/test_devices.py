import json
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.db.models import AlertRow, DeviceRow
from app.main import create_app
from app.models import AlertResponse, DeviceCreate, StatusUpdate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services import device_service
from scripts.seed_devices import main as seed_devices


@pytest.fixture(autouse=True)
def temporary_database(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'netpulse.db').as_posix()}",
        connect_args={"check_same_thread": False},
    )
    try:
        database.Base.metadata.create_all(bind=engine)
        monkeypatch.setattr(database, "engine", engine)
        monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
        yield
    finally:
        engine.dispose()


@pytest.fixture
def traced_app() -> Iterator[FastAPI]:
    app = create_app()

    def override_get_session() -> Iterator[Session]:
        yield from database.get_session()

    app.dependency_overrides[database.get_session] = override_get_session
    try:
        yield app
    finally:
        app.dependency_overrides.clear()


def test_device_analytics_empty(traced_app: FastAPI) -> None:
    with TestClient(traced_app) as client:
        response = client.get("/analytics/devices")
    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "counts_by_type": [],
        "total_alerts": 0,
        "alert_counts_by_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }


def test_device_analytics_groups_and_ranks(traced_app: FastAPI) -> None:
    router, switch, spare = uuid4(), uuid4(), uuid4()
    now = datetime(2026, 1, 1)
    with database.SessionLocal.begin() as session:
        session.add_all([
            DeviceRow(device_id=router, name="Router", device_type="router",
                      ip_address="192.0.2.1", status="online"),
            DeviceRow(device_id=switch, name="Switch", device_type="switch",
                      ip_address="192.0.2.2", status="online"),
            DeviceRow(device_id=spare, name="Spare", device_type="router",
                      ip_address="192.0.2.3", status="offline"),
            AlertRow(id=1, device_id=router, message="first", timestamp=now),
            AlertRow(id=2, device_id=router, message="tie winner", timestamp=now),
            AlertRow(id=3, device_id=router, message="older", timestamp=now - timedelta(days=1)),
            AlertRow(id=4, device_id=switch, message="newest", timestamp=now + timedelta(days=1)),
            AlertRow(id=5, device_id=uuid4(), message="unmatched", timestamp=now),
        ])
    with TestClient(traced_app) as client:
        response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-test"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-test"
    data = response.json()
    assert (data["total_devices"], data["online_count"], data["offline_count"]) == (3, 2, 1)
    assert data["counts_by_type"] == [
        {"device_type": "router", "online_count": 1, "offline_count": 1},
        {"device_type": "switch", "online_count": 1, "offline_count": 0},
    ]
    assert data["total_alerts"] == 5
    assert data["alert_counts_by_device"] == [
        {"device_id": str(router), "device_name": "Router", "alert_count": 3},
        {"device_id": str(spare), "device_name": "Spare", "alert_count": 0},
        {"device_id": str(switch), "device_name": "Switch", "alert_count": 1},
    ]
    assert data["repeated_alert_devices"] == data["alert_counts_by_device"][:1]
    assert [item["id"] for item in data["latest_alerts"]] == [4, 2]
    assert data["latest_alerts"][1] == {
        "id": 2, "device_id": str(router), "device_name": "Router",
        "message": "tie winner", "timestamp": "2026-01-01T00:00:00Z",
    }


@pytest.mark.parametrize("supplied", [None, "lab-trace-101", "invalid value", "x" * 65])
def test_request_id_header_and_completion(
    traced_app: FastAPI, capfd: pytest.CaptureFixture[str], supplied: str | None,
) -> None:
    headers = {"X-Request-ID": supplied} if supplied is not None else {}
    with TestClient(traced_app) as client:
        response = client.get("/health?token=not-for-logs", headers=headers)
    assert response.status_code == 200
    request_id = response.headers["X-Request-ID"]
    if supplied == "lab-trace-101":
        assert request_id == supplied
    else:
        assert UUID(hex=request_id).hex == request_id
    output = capfd.readouterr().err
    assert "not-for-logs" not in output
    event, = map(json.loads, output.splitlines())
    assert event["event"] == "request_completed"
    assert event["request_id"] == request_id
    assert event["level"] == "info"
    assert event["path"] == "/health"
    assert event["method"] == "GET"
    assert event["status_code"] == 200
    assert event["duration_ms"] >= 0
    assert datetime.fromisoformat(event["timestamp"]).utcoffset() == timedelta(0)


def test_offline_workflow_and_missing_device_use_request_context(
    traced_app: FastAPI, capfd: pytest.CaptureFixture[str],
) -> None:
    with TestClient(traced_app) as client:
        created = client.post(
            "/devices",
            json={"name": "trace-switch", "device_type": "switch", "ip_address": "192.0.2.1"},
        )
        assert created.status_code == 201
        device_id = created.json()["device_id"]
        path = f"/devices/{device_id}/status"
        headers = {"X-Request-ID": "lab-trace-401"}
        response = client.patch(path, json={"status": "offline"}, headers=headers)
        assert response.status_code == 200
        assert response.headers["X-Request-ID"] == "lab-trace-401"
        assert client.patch(path, json={"status": "offline"}).status_code == 200
        assert [alert["device_id"] for alert in client.get("/alerts").json()] == [device_id]
        missing_id = str(uuid4())
        missing = client.get(
            f"/devices/{missing_id}", headers={"X-Request-ID": "lab-trace-301"}
        )
        assert missing.status_code == 404
        assert missing.headers["X-Request-ID"] == "lab-trace-301"

    events = list(map(json.loads, capfd.readouterr().err.splitlines()))
    workflow = [e for e in events if e["request_id"] == "lab-trace-401"]
    assert [e["event"] for e in workflow] == [
        "device_status_changed", "offline_alert_created", "request_completed",
    ]
    assert [e["device_id"] for e in workflow[:2]] == [device_id, device_id]
    assert workflow[-1]["path"] == "/devices/{device_id}/status"
    assert sum(e["event"] == "offline_alert_created" for e in events) == 1
    failure = [e for e in events if e["request_id"] == "lab-trace-301"]
    assert [e["event"] for e in failure] == ["device_not_found", "request_completed"]
    assert failure[0]["level"] == "warning"
    assert failure[0]["device_id"] == missing_id
    assert failure[1]["status_code"] == 404


def test_sensitive_log_fields_are_masked(
    traced_app: FastAPI, capfd: pytest.CaptureFixture[str],
) -> None:
    with TestClient(traced_app):
        structlog.get_logger("app.test").info(
            "redaction_demo", device_id="RTR-TEST", ToKeN="DEMO-DO-NOT-USE"
        )
    output = capfd.readouterr().err
    assert "DEMO-DO-NOT-USE" not in output
    event = json.loads(output)
    assert event["ToKeN"] == "***"
    assert event["device_id"] == "RTR-TEST"


def test_devices_and_alerts_survive_app_restart() -> None:
    with TestClient(create_app()) as client:
        created = client.post(
            "/devices",
            json={"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"},
        )
        assert created.status_code == 201
        device_id = created.json()["device_id"]
        updated = client.patch(f"/devices/{device_id}/status", json={"status": "offline"})
        assert updated.status_code == 200
        alerts = client.get("/alerts").json()
        assert len(alerts) == 1

    with TestClient(create_app()) as client:
        assert client.get("/devices").json() == [updated.json()]
        assert client.get("/alerts").json() == alerts


def test_commit_failure_rolls_back_status_and_alert(
    capfd: pytest.CaptureFixture[str],
) -> None:
    def fail_commit(session: Session) -> None:
        session.flush()
        raise RuntimeError("simulated commit failure")

    with TestClient(create_app(), raise_server_exceptions=False) as client:
        created = client.post(
            "/devices",
            json={"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"},
        )
        assert created.status_code == 201
        path = f"/devices/{created.json()['device_id']}"
        event.listen(database.SessionLocal, "before_commit", fail_commit, once=True)

        failed = client.patch(
            f"{path}/status",
            json={"status": "offline"},
            headers={"X-Request-ID": "rollback-trace"},
        )
        assert failed.status_code == 500
        assert failed.headers["X-Request-ID"] == "rollback-trace"
        assert client.get(path).json() == created.json()
        assert client.get("/alerts").json() == []

    output = capfd.readouterr().err
    assert "simulated commit failure" not in output
    events = [event for event in map(json.loads, output.splitlines())
              if event["request_id"] == "rollback-trace"]
    assert [event["event"] for event in events[-2:]] == ["request_failed", "request_completed"]
    assert events[-2]["level"] == "error"
    assert events[-2]["error_type"] == "RuntimeError"
    assert events[-2]["stack_trace"]
    assert events[-1]["status_code"] == 500


def test_request_failure_after_staging_status_and_alert_rolls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    save_alert = SQLAlchemyDeviceRepository.save_alert

    def stage_alert_then_fail(
        self: SQLAlchemyDeviceRepository, alert: AlertResponse
    ) -> None:
        save_alert(self, alert)
        raise RuntimeError("simulated failure after staging alert")

    with TestClient(create_app()) as client:
        created = client.post(
            "/devices",
            json={"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"},
        )
        assert created.status_code == 201
        device_id = UUID(created.json()["device_id"])
        monkeypatch.setattr(SQLAlchemyDeviceRepository, "save_alert", stage_alert_then_fail)

        with pytest.raises(RuntimeError, match="simulated failure after staging alert"):
            client.patch(f"/devices/{device_id}/status", json={"status": "offline"})

    with database.SessionLocal() as session:
        repository = SQLAlchemyDeviceRepository(session)
        device = repository.get_device(device_id)
        assert device is not None and device.status == "online"
        assert repository.list_alerts() == []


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
    capfd: pytest.CaptureFixture[str], status_fields: dict[str, str], expected_status: str
) -> None:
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

    events = [json.loads(line) for line in capfd.readouterr().err.splitlines()]
    registered = [event for event in events if event["event"] == "device_registered"]
    assert len(registered) == 1
    assert registered[0]["device_id"] == device["device_id"]
    assert registered[0]["level"] == "info"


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


def test_list_devices_filters_and_paginates_in_device_id_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ids = iter(UUID(int=value) for value in range(13, 0, -1))
    monkeypatch.setattr(device_service, "uuid4", lambda: next(ids))
    with TestClient(create_app()) as client:
        for index in range(13):
            assert client.post("/devices", json={
                "name": f"{'Cisco' if index % 2 == 0 else 'Other'} {index}",
                "device_type": "router" if index % 2 == 0 else "switch",
                "status": "offline" if index % 3 == 0 else "online",
                "ip_address": "192.0.2.1",
            }).status_code == 201

        all_devices = client.get("/devices").json()
        assert len(all_devices) == 13
        assert len(client.get("/devices?status=offline").json()) == 5
        routers = [device for device in all_devices if device["device_type"] == "router"]
        assert len(routers) == 7
        assert client.get("/devices?device_type=router").json() == routers
        assert client.get("/devices?search=cIsCo").json() == routers
        ordered = sorted(all_devices, key=lambda device: device["device_id"])
        response = client.get("/devices?limit=5&offset=5", headers={"X-Request-ID": "page-test"})
        assert response.headers["X-Request-ID"] == "page-test"
        assert response.json() == ordered[5:10]
        assert client.get("/devices?offset=0").json() == ordered[:10]
        assert client.get("/devices?status=offline&search=Cisco&limit=1").json() == [
            next(device for device in ordered if device["status"] == "offline" and
                 device["name"].startswith("Cisco"))
        ]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_list_devices_rejects_invalid_pagination(query: str) -> None:
    with TestClient(create_app()) as client:
        assert client.get(f"/devices?{query}").status_code == 422


def test_seed_skips_existing_names_without_overwriting(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with TestClient(create_app()) as client:
        response = client.post("/devices", json={
            "name": "Cisco-Core-Router-01",
            "device_type": "router",
            "ip_address": "192.0.2.99",
            "status": "offline",
        })
        assert response.status_code == 201
        existing = response.json()

        seed_devices()
        assert capsys.readouterr().out.endswith("Inserted: 14; skipped: 1\n")
        devices = client.get("/devices").json()
        assert len(devices) == 15
        assert existing in devices
        assert len(client.get("/devices?status=offline").json()) == 5
        assert client.get("/alerts").json() == []

        seed_devices()
        assert capsys.readouterr().out.endswith("Inserted: 0; skipped: 15\n")
        assert client.get("/devices").json() == devices


def test_device_summary_is_empty_before_registration() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/devices/summary")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_device_summary_counts_statuses_and_sorts_unique_types() -> None:
    with TestClient(create_app()) as client:
        for index, (device_type, device_status) in enumerate(
            [("switch", "online"), ("router", "offline"), ("switch", "online")], start=1
        ):
            created = client.post(
                "/devices",
                json={
                    "name": f"device-{index}",
                    "device_type": device_type,
                    "ip_address": f"192.0.2.{index}",
                    "status": device_status,
                },
            )
            assert created.status_code == 201

        response = client.get("/devices/summary")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_probe_simulates_reachability_without_changing_device_state() -> None:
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

        response = client.get(f"{path}/probe")

        assert response.status_code == 200
        assert response.json() == {
            "device_id": device["device_id"],
            "reachable": True,
            "simulated": True,
        }
        assert client.get(path).json() == device
        assert client.get("/alerts").json() == []


def test_missing_device_returns_not_found() -> None:
    device_id = uuid4()
    path = f"/devices/{device_id}"
    with TestClient(create_app()) as client:
        fetched = client.get(path)
        updated = client.patch(f"{path}/status", json={"status": "online"})
        probed = client.get(f"{path}/probe")

    for response in (fetched, updated, probed):
        assert response.status_code == 404
        assert response.json() == {"detail": f"Device {device_id} not found"}


def test_duplicate_device_id_returns_conflict(monkeypatch: pytest.MonkeyPatch) -> None:
    device_id = uuid4()
    monkeypatch.setattr(device_service, "uuid4", lambda: device_id)
    payload = {"name": "switch-01", "device_type": "switch", "ip_address": "192.0.2.1"}
    with TestClient(create_app()) as client:
        assert client.post("/devices", json=payload).status_code == 201
        response = client.post("/devices", json=payload)

    assert response.status_code == 409
    assert response.json() == {"detail": f"Device {device_id} already exists"}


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
