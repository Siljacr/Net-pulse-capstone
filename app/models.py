import ipaddress
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Office router",
                    "device_type": "router",
                    "ip_address": "192.168.1.1",
                    "status": "online",
                }
            ]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            ipaddress.IPv4Address(value)
        except ValueError as error:
            raise ValueError("ip_address must be a valid IPv4 address") from error
        return value


class DeviceResponse(DeviceCreate):
    device_id: UUID


class DeviceSummaryResponse(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class StatusUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"status": "offline"}]}
    )

    status: DeviceStatus


class AlertResponse(BaseModel):
    device_id: UUID
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DeviceTotals(BaseModel):
    total: int
    online: int
    offline: int


class DeviceTypeStatusAnalytics(BaseModel):
    device_type: DeviceType
    online: int
    offline: int


class AlertCountByDevice(BaseModel):
    device_id: UUID
    device_name: str
    alert_count: int


class RepeatedAlertDevice(BaseModel):
    device_id: UUID
    device_name: str
    alert_count: int


class LatestAlert(BaseModel):
    alert_id: int
    device_id: UUID
    device_name: str
    message: str
    timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
    device_totals: DeviceTotals
    device_type_status: list[DeviceTypeStatusAnalytics]
    total_alerts: int
    repeated_alert_device_count: int
    alert_counts_by_device: list[AlertCountByDevice]
    repeated_alert_devices: list[RepeatedAlertDevice]
    latest_alerts: list[LatestAlert]


class HealthResponse(BaseModel):
    status: Literal["ok"]
