from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, JSON, DateTime
from app.db.database import Base


def _utc_now():
    return datetime.now(timezone.utc)


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"

    id = Column(String, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=_utc_now)
    food_type = Column(String, nullable=True)
    food_type_confidence = Column(Float, nullable=True)
    freshness_stage = Column(String, nullable=False)
    freshness_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=False)
    analysis_mode = Column(String, nullable=False)
    input_sources = Column(JSON, nullable=False)
    estimated_shelf_life_min = Column(Integer, nullable=True)
    estimated_shelf_life_max = Column(Integer, nullable=True)
    result_json = Column(JSON, nullable=False)


class FeedbackComment(Base):
    __tablename__ = "feedback_comments"

    id = Column(String, primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), default=_utc_now)
    author_name = Column(String, nullable=False, default="Anonymous Tester")
    category = Column(String, nullable=False, default="General")
    comment = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")  # "pending", "read", "resolved"
    tag = Column(String, nullable=True, default="Suggestion")
    admin_notes = Column(String, nullable=True)
