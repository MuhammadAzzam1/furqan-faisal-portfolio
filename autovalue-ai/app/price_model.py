"""Inference service for the AutoValue CatBoost price model."""

from functools import lru_cache
from pathlib import Path
import os

import joblib
from app.schemas import CURRENT_YEAR, CarInput, PriceEstimate


NUM_FEATURES = ["car_age", "mileage_km", "engine_value", "num_features"]
CAT_FEATURES = [
    "fuel",
    "transmission",
    "city",
    "color",
    "assembly",
    "body_type",
    "brand",
    "model",
    "engine_unit",
]
MODEL_FEATURES = NUM_FEATURES + CAT_FEATURES

# This is the CatBoost test-set MAPE measured during V1 evaluation.
DEFAULT_ERROR_MARGIN = 0.102
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "autovalue_catboost_model.pkl"


class ModelUnavailableError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def load_model():
    model_path = Path(os.getenv("AUTOVALUE_MODEL_PATH", DEFAULT_MODEL_PATH))
    if not model_path.is_file():
        raise ModelUnavailableError(f"Trained model was not found at {model_path}")
    return joblib.load(model_path)


def build_features(car: CarInput) -> list[list[object]]:
    row = {
        "car_age": CURRENT_YEAR - car.year,
        "mileage_km": car.mileage_km,
        "engine_value": car.engine_value,
        "num_features": car.feature_count,
        "fuel": car.fuel,
        "transmission": car.transmission,
        "city": car.city,
        "color": car.color,
        "assembly": car.assembly,
        "body_type": car.body_type,
        "brand": car.brand,
        "model": car.model,
        "engine_unit": "cc",
    }
    return [[row[feature] for feature in MODEL_FEATURES]]


def estimate_price(car: CarInput) -> PriceEstimate:
    model = load_model()
    features = build_features(car)
    prediction = max(float(model.predict(features)[0]), 0.0)
    low = prediction * (1 - DEFAULT_ERROR_MARGIN)
    high = prediction * (1 + DEFAULT_ERROR_MARGIN)

    return PriceEstimate(
        estimated_price_pkr=round(prediction),
        estimated_range_low_pkr=round(low),
        estimated_range_high_pkr=round(high),
        error_margin_percent=DEFAULT_ERROR_MARGIN * 100,
        note=(
            "This is an indicative historical listing-price estimate. "
            "It is based on the V1 training dataset and is not a guaranteed sale price."
        ),
    )

