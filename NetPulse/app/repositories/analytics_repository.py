from datetime import timezone

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertCount,
    DeviceAnalyticsResponse,
    DeviceTypeAnalytics,
    LatestDeviceAlert,
)

device = DeviceRow
alert = AlertRow
online = device.status == "online"
offline = device.status == "offline"
device_distribution = (
    select(
        device.device_type,
        func.count().filter(online),
        func.count().filter(offline),
    )
    .where(or_(online, offline))
    .group_by(device.device_type)
    .order_by(device.device_type)
)

alert_count = func.count(alert.id)
device_alerts = select(device.device_id, device.name, alert_count).group_by(
    device.device_id, device.name
)
all_device_alerts = device_alerts.outerjoin(
    alert, device.device_id == alert.device_id
).order_by(device.name, device.device_id)
repeated_device_alerts = (
    device_alerts.join(alert, device.device_id == alert.device_id)
    .having(alert_count > 1)
    .order_by(alert_count.desc(), device.name, device.device_id)
)

ranked_alerts = select(
    alert.id,
    func.row_number()
    .over(partition_by=alert.device_id, order_by=(alert.timestamp.desc(), alert.id.desc()))
    .label("alert_rank"),
).subquery()
latest_device_alerts = (
    select(alert, device.name)
    .join(device, device.device_id == alert.device_id)
    .join(ranked_alerts, and_(ranked_alerts.c.id == alert.id, ranked_alerts.c.alert_rank == 1))
    .order_by(alert.timestamp.desc(), alert.id.desc())
)


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        distribution = [
            DeviceTypeAnalytics(device_type=kind, online_count=up, offline_count=down)
            for kind, up, down in self._session.execute(device_distribution)
        ]
        online_count = sum(group.online_count for group in distribution)
        offline_count = sum(group.offline_count for group in distribution)
        return DeviceAnalyticsResponse(
            total_devices=online_count + offline_count,
            online_count=online_count,
            offline_count=offline_count,
            counts_by_type=distribution,
            total_alerts=self._session.execute(select(func.count(alert.id))).scalar_one(),
            alert_counts_by_device=[
                DeviceAlertCount(device_id=key, device_name=name, alert_count=count)
                for key, name, count in self._session.execute(all_device_alerts)
            ],
            repeated_alert_devices=[
                DeviceAlertCount(device_id=key, device_name=name, alert_count=count)
                for key, name, count in self._session.execute(repeated_device_alerts)
            ],
            latest_alerts=[
                LatestDeviceAlert(
                    id=row.id,
                    device_id=row.device_id,
                    device_name=name,
                    message=row.message,
                    timestamp=row.timestamp.replace(tzinfo=timezone.utc),
                )
                for row, name in self._session.execute(latest_device_alerts)
            ],
        )
