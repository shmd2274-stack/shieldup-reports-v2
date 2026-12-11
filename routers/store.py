from fastapi import APIRouter, HTTPException
from db.database import db_session
from models.schemas import PredictionIn

router = APIRouter(prefix="/store", tags=["Store"])

VALID_PREDICTIONS = {"Low Risk", "Medium Risk", "High Risk"}

RISK_ORDER = {"Low Risk": 0, "Medium Risk": 1, "High Risk": 2}


@router.post("/prediction", summary="Store a prediction result from the LSTM API")
def store_prediction(data: PredictionIn):
    if data.prediction not in VALID_PREDICTIONS:
        raise HTTPException(
            status_code=422,
            detail=f"prediction must be one of {VALID_PREDICTIONS}"
        )

    probs = data.probabilities
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO predictions
                (user_email, app_name, session_id, prediction, confidence,
                 prob_safe, prob_suspicious, prob_dangerous)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.user_email.strip().lower(),
                data.app_name.strip(),
                data.session_id,
                data.prediction,
                round(data.confidence, 4),
                round(probs.get("Safe", 0.0), 4),
                round(probs.get("Suspicious", 0.0), 4),
                round(probs.get("Dangerous", 0.0), 4),
            ),
        )
    return {"status": "saved", "user_email": data.user_email, "app_name": data.app_name, "prediction": data.prediction}