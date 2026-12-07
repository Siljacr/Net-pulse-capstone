from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    AlertCountByDevice,
    DeviceAnalyticsResponse,
    DeviceTotals,
    DeviceTypeStatusAnalytics,
    LatestAlert,
    RepeatedAlertDevice,
)


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> DeviceAnalyticsResponse:
        total = self.session.scalar(select(func.count()).select_from(DeviceRow)) or 0
        online = self.session.scalar(
            select(func.count())
            .select_from(DeviceRow)
            .where(DeviceRow.status == "online")
        ) or 0
        offline = self.session.scalar(
            select(func.count())
            .select_from(DeviceRow)
            .where(DeviceRow.status == "offline")
        ) or 0

        grouped_rows = self.session.execute(
            select(
                DeviceRow.device_type,
                func.sum(case((DeviceRow.status == "online", 1), else_=0)),
                func.sum(case((DeviceRow.status == "offline", 1), else_=0)),
            )
            .where((DeviceRow.status == "online") | (DeviceRow.status == "offline"))
            .group_by(DeviceRow.device_type)
            .order_by(DeviceRow.device_type)
        ).all()
        grouped_by_type = {
            device_type: (online_for_type or 0, offline_for_type or 0)
            for device_type, online_for_type, offline_for_type in grouped_rows
        }
        device_type_status = [
            DeviceTypeStatusAnalytics(
                device_type=device_type,
                online=grouped_by_type.get(device_type, (0, 0))[0],
                offline=grouped_by_type.get(device_type, (0, 0))[1],
            )
            for device_type in ("router", "switch", "server")
        ]

        total_alerts = self.session.scalar(select(func.count()).select_from(AlertRow)) or 0

        alert_counts = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.name)
        ).all()
        alert_counts_by_device = [
            AlertCountByDevice(
                device_id=device_id,
                device_name=device_name,
                alert_count=alert_count,
            )
            for device_id, device_name, alert_count in alert_counts
        ]

        repeated_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id).label("alert_count"),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.name)
        ).all()
        repeated_alert_devices = [
            RepeatedAlertDevice(
                device_id=device_id,
                device_name=device_name,
                alert_count=alert_count,
            )
            for device_id, device_name, alert_count in repeated_rows
        ]

        latest_timestamp = (
            select(
                AlertRow.device_id.label("device_id"),
                func.max(AlertRow.timestamp).label("latest_timestamp"),
            )
            .group_by(AlertRow.device_id)
            .subquery()
        )
        latest_rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .join(
                latest_timestamp,
                (latest_timestamp.c.device_id == AlertRow.device_id)
                & (latest_timestamp.c.latest_timestamp == AlertRow.timestamp),
            )
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()
        latest_alerts = [
            LatestAlert(
                alert_id=alert_id,
                device_id=device_id,
                device_name=device_name,
                message=message,
                timestamp=timestamp,
            )
            for alert_id, device_id, device_name, message, timestamp in latest_rows
        ]

        return DeviceAnalyticsResponse(
            device_totals=DeviceTotals(total=total, online=online, offline=offline),
            device_type_status=device_type_status,
            total_alerts=total_alerts,
            repeated_alert_device_count=len(repeated_alert_devices),
            alert_counts_by_device=alert_counts_by_device,
            repeated_alert_devices=repeated_alert_devices,
            latest_alerts=latest_alerts,
        )
