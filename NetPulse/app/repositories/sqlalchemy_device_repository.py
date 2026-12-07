from datetime import timezone
from uuid import UUID

from sqlalchemy import literal_column, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, device: DeviceResponse) -> None:
        self._session.add(
            DeviceRow(
                device_id=device.device_id,
                name=device.name,
                device_type=device.device_type,
                ip_address=str(device.ip_address),
                status=device.status,
            )
        )

    def list_devices(self) -> list[DeviceResponse]:
        # Preserve registration order without exposing SQLite's rowid in the API.
        rows = self._session.scalars(select(DeviceRow).order_by(literal_column("rowid")))
        return [DeviceResponse.model_validate(row, from_attributes=True) for row in rows]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self._find_device(device_id)
        if row is None:
            return None
        return DeviceResponse.model_validate(row, from_attributes=True)

    def update_status(self, device_id: UUID, status: DeviceStatus) -> DeviceResponse | None:
        row = self._find_device(device_id)
        if row is None:
            return None
        row.status = status
        return DeviceResponse.model_validate(row, from_attributes=True)

    def _find_device(self, device_id: UUID) -> DeviceRow | None:
        return self._session.scalar(select(DeviceRow).where(DeviceRow.device_id == device_id))

    def save_alert(self, alert: AlertResponse) -> None:
        timestamp = alert.timestamp
        self._session.add(
            AlertRow(
                device_id=alert.device_id,
                message=alert.message,
                timestamp=timestamp.astimezone(timezone.utc) if timestamp.tzinfo else timestamp,
            )
        )

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id))
        return [
            AlertResponse(
                device_id=row.device_id,
                message=row.message,
                timestamp=row.timestamp.replace(tzinfo=timezone.utc),
            )
            for row in rows
        ]
