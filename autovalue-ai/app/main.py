from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app.price_model import ModelUnavailableError, estimate_price, load_model
from app.schemas import CarInput, PriceEstimate


app = FastAPI(title="AutoValue AI", version="0.1.0")


@app.get("/health")
def health_check():
    try:
        load_model()
        return {"status": "ok", "model_loaded": True}
    except ModelUnavailableError as error:
        return {"status": "degraded", "model_loaded": False, "detail": str(error)}


@app.post("/predict", response_model=PriceEstimate)
def predict_price(car: CarInput):
    try:
        return estimate_price(car)
    except ModelUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


PUBLIC_DIR = Path(__file__).resolve().parents[1] / "public"
app.mount("/autovalue-assets", StaticFiles(directory=PUBLIC_DIR), name="site-assets")
app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="site")
