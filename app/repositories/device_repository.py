from uuid import UUID

from app.models import AlertResponse, DeviceResponse, DeviceStatus


class InMemoryDeviceRepository:
    def __init__(self) -> None:
        self._devices: dict[UUID, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        self._devices[device.device_id] = device.model_copy(deep=True)
        return self._devices[device.device_id].model_copy(deep=True)

    def list_devices(
        self,
        search: str | None = None,
        status: str | None = None,
        device_type: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DeviceResponse]:
        devices = list(self._devices.values())

        if search:
            term = search.casefold()
            devices = [
                device
                for device in devices
                if term in device.name.casefold()
                or term in device.ip_address.casefold()
            ]
        if status:
            devices = [device for device in devices if device.status == status]
        if device_type:
            devices = [device for device in devices if device.device_type == device_type]

        devices.sort(key=lambda device: (device.name, device.ip_address, str(device.device_id)))
        return [
            device.model_copy(deep=True)
            for device in devices[offset:offset + limit]
        ]

    def get_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy(deep=True) if device is not None else None

    def update_status(
        self, device_id: UUID, status: DeviceStatus
    ) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None

        updated_device = DeviceResponse.model_validate(
            {**device.model_dump(), "status": status}
        )
        self._devices[device_id] = updated_device
        return updated_device.model_copy(deep=True)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        stored_alert = alert.model_copy(deep=True)
        self._alerts.append(stored_alert)
        return stored_alert.model_copy(deep=True)

    def list_alerts(self, device_id: UUID | None = None) -> list[AlertResponse]:
        alerts = (
            alert for alert in self._alerts
            if device_id is None or alert.device_id == device_id
        )
        return [alert.model_copy(deep=True) for alert in alerts]

    def delete_device(self, device_id: UUID) -> DeviceResponse | None:
        device = self._devices.pop(device_id, None)
        return device.model_copy(deep=True) if device is not None else None
