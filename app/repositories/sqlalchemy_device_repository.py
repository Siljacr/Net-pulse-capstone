from datetime import timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _to_device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id,
            message=row.message,
            timestamp=timestamp,
        )

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        row = DeviceRow(
            device_id=device.device_id,
            name=device.name,
            device_type=device.device_type,
            ip_address=device.ip_address,
            status=device.status,
        )
        self.session.add(row)
        return self._to_device(row)

    def list_devices(
        self,
        search: str | None = None,
        status: str | None = None,
        device_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        statement = select(DeviceRow)

        if search:
            term = search.casefold()
            statement = statement.where(
                or_(
                    func.lower(DeviceRow.name).contains(term),
                    func.lower(DeviceRow.ip_address).contains(term),
                )
            )
        if status:
            statement = statement.where(DeviceRow.status == status)
        if device_type:
            statement = statement.where(DeviceRow.device_type == device_type)

        statement = (
            statement.order_by(DeviceRow.name, DeviceRow.ip_address, DeviceRow.device_id)
            .offset(offset)
            .limit(limit)
        )
        rows = self.session.scalars(statement).all()
        return [self._to_device(row) for row in rows]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._to_device(row) if row is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        row.status = status
        return self._to_device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(
            device_id=alert.device_id,
            message=alert.message,
            timestamp=alert.timestamp,
        )
        self.session.add(row)
        return self._to_alert(row)

    def list_alerts(self, device_id: UUID | None = None) -> list[AlertResponse]:
        statement = select(AlertRow).order_by(AlertRow.id)
        if device_id is not None:
            statement = statement.where(AlertRow.device_id == device_id)
        rows = self.session.scalars(statement).all()
        return [self._to_alert(row) for row in rows]

    def delete_device(self, device_id: UUID) -> DeviceResponse | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None

        device = self._to_device(row)
        self.session.delete(row)
        return device