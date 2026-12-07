from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models import DeviceStatus


class DeviceRow(Base):
    __tablename__ = "devices"

    device_id: Mapped[UUID] = mapped_column(primary_key=True)
    name: Mapped[str]
    device_type: Mapped[str]
    ip_address: Mapped[str]
    status: Mapped[DeviceStatus]


class AlertRow(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[UUID]
    message: Mapped[str]
    timestamp: Mapped[datetime]
