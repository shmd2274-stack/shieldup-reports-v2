# ShieldUp – Reports Storage API

مشروع FastAPI منفصل بيحفظ نتائج الـ LSTM model في SQLite
ويرجع تقارير يومية وأسبوعية لكل app.

---

## هيكل المشروع

```
shieldup_reports/
├── main.py                  ← نقطة الدخول
├── requirements.txt
├── db/
│   └── database.py          ← SQLite setup
├── models/
│   └── schemas.py           ← Pydantic schemas
└── routers/
    ├── store.py             ← POST /store/prediction
    └── reports.py           ← GET /reports/daily | /weekly | /apps
```

---

## تشغيل المشروع

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

Swagger UI: http://localhost:8001/docs

---

## الـ Endpoints

### 1. حفظ prediction

```
POST /store/prediction
```

**Body** (بترسله من الـ LSTM API أو Android app):
```json
{
  "app_name": "Roblox",
  "session_id": "session_abc123",
  "prediction": "High Risk",
  "confidence": 0.91,
  "probabilities": {
    "Safe": 0.03,
    "Suspicious": 0.06,
    "Dangerous": 0.91
  }
}
```

> `prediction` لازم يكون: `"Low Risk"` أو `"Medium Risk"` أو `"High Risk"`

---

### 2. تقرير يومي

```
GET /reports/daily?report_date=2025-10-24
```

لو ما بعتش تاريخ هياخد اليوم الحالي تلقائياً.

**Response:**
```json
{
  "date": "2025-10-24",
  "overall_risk_level": "مرتفع",
  "most_dangerous_app": "Roblox",
  "safest_app": "Pokemon Go",
  "apps": [
    {
      "app_name": "Roblox",
      "total_sessions": 48,
      "highest_risk": "High Risk",
      "avg_confidence": 0.87,
      "risk_counts": {
        "Low Risk": 5,
        "Medium Risk": 10,
        "High Risk": 33
      }
    }
  ]
}
```

| حقل | معناه |
|-----|-------|
| `overall_risk_level` | مستوى الخطر العام لليوم (منخفض/متوسط/مرتفع) |
| `most_dangerous_app` | أكتر app خطر في اليوم |
| `safest_app` | أأمن app في اليوم |
| `highest_risk` | أعلى risk للـ app دي في اليوم |
| `risk_counts` | عدد sessions لكل مستوى خطر |

---

### 3. تقرير أسبوعي (7 أيام)

```
GET /reports/weekly?start=2025-10-24
```

لو ما بعتش start هياخد آخر 7 أيام.

**Response:**
```json
{
  "week_start": "2025-10-24",
  "week_end": "2025-10-30",
  "most_dangerous_app": "Roblox",
  "apps": [
    {
      "app_name": "Roblox",
      "peak_risk_day": "2025-10-26",
      "peak_risk": "High Risk",
      "avg_confidence": 0.84,
      "daily_risks": {
        "2025-10-24": "High Risk",
        "2025-10-25": "Medium Risk",
        "2025-10-26": "High Risk"
      }
    }
  ]
}
```

---

### 4. قائمة الـ apps المحفوظة

```
GET /reports/apps
```

---

## كيفية الربط مع الـ LSTM API

بعد ما الـ LSTM API يرد، ابعت الـ response فوراً لـ Reports API:

```python
import httpx

# بعد /predict
lstm_response = {
    "session_id": data.session_id,
    "prediction": "High Risk",
    "confidence": 0.91,
    "probabilities": {"Safe": 0.03, "Suspicious": 0.06, "Dangerous": 0.91}
}

# أضف app_name وابعت للـ Reports API
store_payload = {**lstm_response, "app_name": "Roblox"}
httpx.post("http://localhost:8001/store/prediction", json=store_payload)
```

---

## متغيرات البيئة

| متغير | الافتراضي | الوصف |
|-------|-----------|-------|
| `DB_PATH` | `shieldup.db` | مسار ملف SQLite |
