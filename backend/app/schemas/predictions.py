from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models import RiskLevel


class RiskDriver(BaseModel):
    """One term of the score, so "why am I yellow" has an answer.

    ``factor`` is a stable key the app translates, ``value`` the input the
    player recognises (her soreness, her ACWR) and ``points`` what it added.
    """

    factor: str
    value: float | None = None
    points: float


class RiskPredictionResponse(BaseModel):
    id: int
    player_id: int
    player_name: str | None = None
    date: date
    risk_score: float
    risk_level: RiskLevel
    model_version: str
    features_used: dict
    # Empty whenever the score did not come from arithmetic anyone can follow -
    # a trained forest has no such breakdown, and a made-up one would be worse
    # than none. The thresholds travel with it so the app shows the same
    # numbers the score is judged against.
    drivers: list[RiskDriver] = []
    green_below: float | None = None
    red_from: float | None = None
    player_position: str | None = None
    latest_training_date: date | None = None
    latest_session_rpe: int | None = None
    latest_session_type: str | None = None
    latest_participation_status: str | None = None
    latest_injury_date: date | None = None
    latest_pain_intensity: int | None = None
    latest_medical_attention: bool | None = None
    latest_time_loss_days: int | None = None

    model_config = ConfigDict(from_attributes=True)


class ModelTrainingStatusResponse(BaseModel):
    status: str
    updated_at: str
    last_success_at: str | None = None
    last_failure_at: str | None = None
    error: str | None = None
    metrics: dict | None = None
    context: dict | None = None
