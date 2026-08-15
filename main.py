from datetime import datetime, timezone, timedelta
from typing import List

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import desc

import models
import schemas
from database import engine, get_db, Base
from config import STATIONS, STATION_LOOKUP, FLOW_IMBALANCE_THRESHOLD, ALERT_DEBOUNCE_SECONDS, MODEL_PATH
from ml_model import load_model, predict

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Pipeline Mainline Monitoring System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    ml_model = load_model(MODEL_PATH)
except FileNotFoundError:
    ml_model = None
    print("WARNING: model.pkl not found. Run 'python train_offline.py' first.")


@app.get("/")
def root():
    return {"status": "ok", "message": "Pipeline monitoring API is running"}


@app.get("/stations")
def get_stations():
    return STATIONS


def _physics_flow_imbalance(db: Session, station_id: str, current_flow: float) -> bool:
    """Compare this station's flow against the next downstream station's latest flow."""
    station = STATION_LOOKUP[station_id]
    downstream_candidates = [s for s in STATIONS if s["distance_km"] > station["distance_km"]]
    if not downstream_candidates:
        return False
    next_station = min(downstream_candidates, key=lambda s: s["distance_km"])

    latest_downstream = (
        db.query(models.SensorReading)
        .filter(models.SensorReading.station_id == next_station["id"])
        .order_by(desc(models.SensorReading.timestamp))
        .first()
    )
    if latest_downstream is None:
        return False

    imbalance = current_flow - latest_downstream.flow
    return imbalance > FLOW_IMBALANCE_THRESHOLD


def _recent_alert_exists(db: Session, station_id: str) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=ALERT_DEBOUNCE_SECONDS)
    recent = (
        db.query(models.Alert)
        .filter(models.Alert.station_id == station_id, models.Alert.timestamp >= cutoff)
        .first()
    )
    return recent is not None


@app.post("/ingest", response_model=schemas.IngestResponse)
def ingest_reading(reading_in: schemas.SensorReadingIn, db: Session = Depends(get_db)):
    if reading_in.station_id not in STATION_LOOKUP:
        raise HTTPException(status_code=400, detail="Unknown station_id")
    if ml_model is None:
        raise HTTPException(status_code=503, detail="Model not trained yet. Run train_offline.py")

    score, ml_flag = predict(
        ml_model, reading_in.station_id, reading_in.pressure, reading_in.flow, reading_in.temperature
    )
    physics_flag = _physics_flow_imbalance(db, reading_in.station_id, reading_in.flow)
    is_anomaly = ml_flag or physics_flag

    reading = models.SensorReading(
        station_id=reading_in.station_id,
        pressure=reading_in.pressure,
        flow=reading_in.flow,
        temperature=reading_in.temperature,
        anomaly_score=score,
        is_anomaly=is_anomaly,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)

    alert_created = False
    if is_anomaly and not _recent_alert_exists(db, reading_in.station_id):
        severity = "high" if (ml_flag and physics_flag) else "medium"
        reasons = []
        if ml_flag:
            reasons.append("AI model detected abnormal sensor pattern")
        if physics_flag:
            reasons.append("flow imbalance vs downstream station (mass-balance check)")
        description = "; ".join(reasons)

        alert = models.Alert(
            station_id=reading_in.station_id,
            description=description,
            severity=severity,
            estimated_location_km=STATION_LOOKUP[reading_in.station_id]["distance_km"],
            anomaly_score=score,
        )
        db.add(alert)
        db.commit()
        alert_created = True

    return schemas.IngestResponse(reading=reading, is_anomaly=is_anomaly, alert_created=alert_created)


@app.get("/readings/latest", response_model=List[schemas.SensorReadingOut])
def latest_readings(db: Session = Depends(get_db)):
    """Latest reading for every station."""
    results = []
    for station in STATIONS:
        reading = (
            db.query(models.SensorReading)
            .filter(models.SensorReading.station_id == station["id"])
            .order_by(desc(models.SensorReading.timestamp))
            .first()
        )
        if reading:
            results.append(reading)
    return results


@app.get("/readings/history/{station_id}", response_model=List[schemas.SensorReadingOut])
def reading_history(station_id: str, limit: int = 100, db: Session = Depends(get_db)):
    if station_id not in STATION_LOOKUP:
        raise HTTPException(status_code=400, detail="Unknown station_id")
    readings = (
        db.query(models.SensorReading)
        .filter(models.SensorReading.station_id == station_id)
        .order_by(desc(models.SensorReading.timestamp))
        .limit(limit)
        .all()
    )
    return list(reversed(readings))


@app.get("/alerts", response_model=List[schemas.AlertOut])
def get_alerts(limit: int = 50, db: Session = Depends(get_db)):
    return (
        db.query(models.Alert)
        .order_by(desc(models.Alert.timestamp))
        .limit(limit)
        .all()
    )


@app.post("/alerts/{alert_id}/acknowledge", response_model=schemas.AlertOut)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(models.Alert).filter(models.Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    db.refresh(alert)
    return alert
