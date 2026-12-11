from pydantic import BaseModel
from typing import Optional


# ── Incoming from LSTM API ──────────────────────────────────────────────────

class PredictionIn(BaseModel):
    user_email: str
    app_name:   str
    session_id: str
    prediction: str          # "Low Risk" | "Medium Risk" | "High Risk"
    confidence: float
    probabilities: dict      # {"Safe": float, "Suspicious": float, "Dangerous": float}


# ── Report schemas ──────────────────────────────────────────────────────────

class DailyAppSummary(BaseModel):
    app_name:        str
    total_sessions:  int
    highest_risk:    str
    avg_confidence:  float
    risk_counts:     dict    # {"Low Risk": N, "Medium Risk": N, "High Risk": N}


class DailyReport(BaseModel):
    date:               str
    overall_risk_level: str   # "منخفض" | "متوسط" | "مرتفع"
    most_dangerous_app: Optional[str]
    safest_app:         Optional[str]
    apps:               list[DailyAppSummary]


class WeeklyAppSummary(BaseModel):
    app_name:       str
    peak_risk_day:  str
    peak_risk:      str
    avg_confidence: float
    daily_risks:    dict     # {"2025-01-01": "High Risk", ...}


class WeeklyReport(BaseModel):
    week_start:         str
    week_end:           str
    most_dangerous_app: Optional[str]
    apps:               list[WeeklyAppSummary]