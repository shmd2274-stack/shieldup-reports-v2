from fastapi import APIRouter, Query, HTTPException
from datetime import date, timedelta
from db.database import db_session
from models.schemas import DailyReport, DailyAppSummary, WeeklyReport, WeeklyAppSummary

router = APIRouter(prefix="/reports", tags=["Reports"])

RISK_ORDER = {"Low Risk": 0, "Medium Risk": 1, "High Risk": 2}

RISK_ARABIC = {
    "Low Risk":    "منخفض",
    "Medium Risk": "متوسط",
    "High Risk":   "مرتفع",
}


def _highest(risks: list[str]) -> str:
    return max(risks, key=lambda r: RISK_ORDER.get(r, 0))


def _overall_day_risk(apps: list[DailyAppSummary]) -> str:
    if not apps:
        return "منخفض"
    top = _highest([a.highest_risk for a in apps])
    return RISK_ARABIC.get(top, "منخفض")


# ─────────────────────────────────────────────
#  GET /reports/daily
# ─────────────────────────────────────────────
@router.get("/daily", response_model=DailyReport, summary="Daily report for all apps")
def daily_report(
    user_email:  str  = Query(..., description="Parent email address"),
    report_date: date = Query(default=None, description="YYYY-MM-DD, defaults to today"),
):
    target   = report_date or date.today()
    date_str = target.isoformat()

    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT app_name, prediction, confidence
            FROM   predictions
            WHERE  user_email = ? AND date(recorded_at) = ?
            ORDER  BY app_name
            """,
            (user_email.strip().lower(), date_str),
        ).fetchall()

    if not rows:
        return DailyReport(
            date=date_str,
            overall_risk_level="منخفض",
            most_dangerous_app=None,
            safest_app=None,
            apps=[],
        )

    from collections import defaultdict
    grouped: dict[str, list] = defaultdict(list)
    for r in rows:
        grouped[r["app_name"]].append(r)

    apps_summary: list[DailyAppSummary] = []
    for app_name, records in grouped.items():
        predictions = [r["prediction"] for r in records]
        confidences = [r["confidence"] for r in records]

        risk_counts = {"Low Risk": 0, "Medium Risk": 0, "High Risk": 0}
        for p in predictions:
            if p in risk_counts:
                risk_counts[p] += 1

        # Same counts without spaces: the Android app reads LowRisk / MediumRisk / HighRisk
        risk_counts.update({
            "LowRisk":    risk_counts["Low Risk"],
            "MediumRisk": risk_counts["Medium Risk"],
            "HighRisk":   risk_counts["High Risk"],
        })

        apps_summary.append(DailyAppSummary(
            app_name=app_name,
            total_sessions=len(records),
            highest_risk=_highest(predictions),
            avg_confidence=round(sum(confidences) / len(confidences), 3),
            risk_counts=risk_counts,
        ))

    most_dangerous = max(
        apps_summary,
        key=lambda a: (RISK_ORDER[a.highest_risk], a.risk_counts.get("High Risk", 0)),
    ).app_name

    safest = min(
        apps_summary,
        key=lambda a: (RISK_ORDER[a.highest_risk], a.risk_counts.get("High Risk", 0)),
    ).app_name

    return DailyReport(
        date=date_str,
        overall_risk_level=_overall_day_risk(apps_summary),
        most_dangerous_app=most_dangerous,
        safest_app=safest,
        apps=apps_summary,
    )


# ─────────────────────────────────────────────
#  GET /reports/weekly
# ─────────────────────────────────────────────
@router.get("/weekly", response_model=WeeklyReport, summary="7-day weekly report")
def weekly_report(
    user_email: str  = Query(..., description="Parent email address"),
    start:      date = Query(default=None, description="Week start YYYY-MM-DD, defaults to 7 days ago"),
):
    week_start = start or (date.today() - timedelta(days=6))
    week_end   = week_start + timedelta(days=6)

    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT app_name, prediction, confidence,
                   date(recorded_at) AS day
            FROM   predictions
            WHERE  user_email = ? AND date(recorded_at) BETWEEN ? AND ?
            ORDER  BY app_name, day
            """,
            (user_email.strip().lower(), week_start.isoformat(), week_end.isoformat()),
        ).fetchall()

    if not rows:
        return WeeklyReport(
            week_start=week_start.isoformat(),
            week_end=week_end.isoformat(),
            most_dangerous_app=None,
            apps=[],
        )

    from collections import defaultdict
    grouped: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    confidences_by_app: dict[str, list] = defaultdict(list)

    for r in rows:
        grouped[r["app_name"]][r["day"]].append(r["prediction"])
        confidences_by_app[r["app_name"]].append(r["confidence"])

    apps_summary: list[WeeklyAppSummary] = []
    for app_name, days in grouped.items():
        daily_risks = {day: _highest(preds) for day, preds in days.items()}
        peak_day  = max(daily_risks, key=lambda d: RISK_ORDER[daily_risks[d]])
        peak_risk = daily_risks[peak_day]
        confs     = confidences_by_app[app_name]

        apps_summary.append(WeeklyAppSummary(
            app_name=app_name,
            peak_risk_day=peak_day,
            peak_risk=peak_risk,
            avg_confidence=round(sum(confs) / len(confs), 3),
            daily_risks=daily_risks,
        ))

    most_dangerous = max(
        apps_summary,
        key=lambda a: RISK_ORDER[a.peak_risk],
    ).app_name

    return WeeklyReport(
        week_start=week_start.isoformat(),
        week_end=week_end.isoformat(),
        most_dangerous_app=most_dangerous,
        apps=apps_summary,
    )


# ─────────────────────────────────────────────
#  GET /reports/apps
# ─────────────────────────────────────────────
@router.get("/apps", summary="List all app names for a specific user")
def list_apps(user_email: str = Query(..., description="Parent email address")):
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT app_name
            FROM   predictions
            WHERE  user_email = ?
            ORDER  BY app_name
            """,
            (user_email.strip().lower(),),
        ).fetchall()
    return {"user_email": user_email, "apps": [r["app_name"] for r in rows]}