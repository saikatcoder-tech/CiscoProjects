from datetime import datetime
from ipaddress import IPv4Address
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

DeviceStatus = Literal["online", "offline"]
DeviceType = Literal["router", "switch", "server"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "switch-01",
                    "device_type": "switch",
                    "ip_address": "192.0.2.1",
                    "status": "online",
                }
            ]
        }
    )

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    device_type: DeviceType
    ip_address: IPv4Address
    status: DeviceStatus = "online"


class DeviceResponse(DeviceCreate):
    model_config = ConfigDict(frozen=True, json_schema_extra=None)

    device_id: UUID


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class StatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: DeviceStatus


class ErrorResponse(BaseModel):
    detail: str


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime


class DeviceTypeAnalytics(BaseModel):
    device_type: str
    online_count: int
    offline_count: int


class DeviceAlertCount(BaseModel):
    device_id: UUID
    device_name: str
    alert_count: int


class LatestDeviceAlert(AlertResponse):
    id: int
    device_name: str


class DeviceAnalyticsResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    counts_by_type: list[DeviceTypeAnalytics]
    total_alerts: int
    alert_counts_by_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestDeviceAlert]


class HealthResponse(BaseModel):
    status: Literal["ok"]
