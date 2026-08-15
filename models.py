from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean
from datetime import datetime, timezone
from database import Base


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    station_id = Column(String, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    pressure = Column(Float)
    flow = Column(Float)
    temperature = Column(Float)
    anomaly_score = Column(Float)
    is_anomaly = Column(Boolean, default=False)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    station_id = Column(String, index=True)
    description = Column(String)
    severity = Column(String)  # "low", "medium", "high"
    estimated_location_km = Column(Float, nullable=True)
    anomaly_score = Column(Float)
    acknowledged = Column(Boolean, default=False)
