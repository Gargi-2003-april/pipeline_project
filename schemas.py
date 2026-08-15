from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SensorReadingIn(BaseModel):
    station_id: str
    pressure: float
    flow: float
    temperature: float


class SensorReadingOut(BaseModel):
    id: int
    station_id: str
    timestamp: datetime
    pressure: float
    flow: float
    temperature: float
    anomaly_score: float
    is_anomaly: bool

    class Config:
        from_attributes = True


class AlertOut(BaseModel):
    id: int
    timestamp: datetime
    station_id: str
    description: str
    severity: str
    estimated_location_km: Optional[float]
    anomaly_score: float
    acknowledged: bool

    class Config:
        from_attributes = True


class IngestResponse(BaseModel):
    reading: SensorReadingOut
    is_anomaly: bool
    alert_created: bool
