# AutoValue AI

AutoValue AI estimates an indicative used-car listing-price range for Pakistan from vehicle details. The app pairs a trained CatBoost model with a responsive web form and a FastAPI prediction endpoint.

## Demo

Enter a vehicle's make, model, year, mileage, engine size, fuel, transmission, assembly, body type and city. The API returns a point estimate and an indicative range in PKR.

## Stack

- Python, FastAPI and Pydantic for the API and input validation
- CatBoost, Pandas and Joblib for inference
- HTML, CSS and JavaScript for the responsive interface
- Vercel's Python runtime for deployment

## Run locally

Use Python 3.12 for the supplied CatBoost model.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` for the estimator or `http://127.0.0.1:8000/docs` for the API documentation.

## API

`POST /predict` accepts a validated vehicle object. For example:

```json
{
  "year": 2018,
  "mileage_km": 60000,
  "engine_value": 1800,
  "fuel": "Petrol",
  "transmission": "Automatic",
  "city": "Lahore",
  "assembly": "Local",
  "body_type": "Sedan",
  "brand": "Honda",
  "model": "Civic"
}
```

`GET /health` reports whether the model can be loaded.

## Model limitation

V1 measured 10.2% MAPE on its held-out evaluation set. This historical listing-price estimate is a guide, not a guaranteed sale price; condition, documentation, demand and negotiation can change a car's actual value.

The original listing dataset and local agent database are excluded from this repository.


## Standalone Vercel deployment

This folder can be deployed independently as the `autovalue-ai` Vercel project with this directory as its root. The project uses `index.py` to serve the estimator and preserve the `/api/autovalue` endpoints. Add `GROQ_API_KEY` to the standalone Vercel project's Production environment to enable the chatbot there.
