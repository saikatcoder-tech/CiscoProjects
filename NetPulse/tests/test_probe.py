import asyncio

from app.services.probe import simulate_device_probe


def test_simulated_device_probe() -> None:
    assert asyncio.run(simulate_device_probe("switch-01")) == {
        "device_id": "switch-01",
        "reachable": True,
        "simulated": True,
    }
