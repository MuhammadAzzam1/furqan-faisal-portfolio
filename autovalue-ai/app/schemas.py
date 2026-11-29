from typing import Literal

from pydantic import BaseModel, Field, field_validator


CURRENT_YEAR = 2026


class CarInput(BaseModel):
    """Validated vehicle information required by the trained price model."""

    year: int = Field(ge=1950, le=CURRENT_YEAR)
    mileage_km: int = Field(ge=0, le=1_000_000)
    engine_value: int = Field(ge=1, le=10_000)
    fuel: str = Field(min_length=1, max_length=40)
    transmission: Literal["Automatic", "Manual"]
    city: str = Field(min_length=1, max_length=80)
    assembly: Literal["Local", "Imported"]
    body_type: str = Field(min_length=1, max_length=80)
    brand: str = Field(min_length=1, max_length=80)
    model: str = Field(min_length=1, max_length=120)
    color: str = Field(default="Unknown", min_length=1, max_length=80)
    feature_count: int = Field(default=0, ge=0, le=100)

    @field_validator("fuel", "city", "body_type", "brand", "model", "color", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = str(value).strip()
        if not value:
            raise ValueError("This field cannot be blank")
        return value


class PriceEstimate(BaseModel):
    estimated_price_pkr: int
    estimated_range_low_pkr: int
    estimated_range_high_pkr: int
    error_margin_percent: float
    currency: str = "PKR"
    note: str
