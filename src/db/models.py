"""SQLAlchemy Relational Database Models for AgroIntel."""

from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class DistrictRecord(Base):
    __tablename__ = "districts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    state_name = Column(String(100), nullable=False)
    district_name = Column(String(100), nullable=False, unique=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class PredictionAuditLog(Base):
    __tablename__ = "prediction_audit"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    state = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    season = Column(String(50), nullable=False)
    
    # Soil Inputs
    n_content = Column(Float, nullable=False)
    p_content = Column(Float, nullable=False)
    k_content = Column(Float, nullable=False)
    ph_level = Column(Float, nullable=False)
    
    # Outputs
    recommended_crop = Column(String(100), nullable=False)
    suitability_probability = Column(Float, nullable=False)
    expected_yield = Column(Float, nullable=False)
    conservative_yield = Column(Float, nullable=False)
    optimistic_yield = Column(Float, nullable=False)
    climate_risk_score = Column(Float, nullable=False)
    risk_category = Column(String(50), nullable=False)
    decision_score = Column(Float, nullable=False)
    
    model_version = Column(String(50), default="1.0.0")


class ModelMetadataRecord(Base):
    __tablename__ = "model_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False)
    version = Column(String(50), nullable=False)
    trained_at = Column(DateTime, default=datetime.utcnow)
    accuracy_or_r2 = Column(Float, nullable=False)
    mae_or_ece = Column(Float, nullable=False)
    metrics_json = Column(Text, nullable=True)
    artifact_path = Column(String(255), nullable=True)


class ScenarioAuditLog(Base):
    __tablename__ = "scenario_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    scenario_name = Column(String(100), nullable=False)
    temp_delta = Column(Float, nullable=False)
    rainfall_delta_pct = Column(Float, nullable=False)
    top_crop = Column(String(100), nullable=False)
    is_ood = Column(Boolean, default=False)
    ood_warning = Column(Text, nullable=True)
