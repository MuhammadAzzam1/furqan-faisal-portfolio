import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.price_model import ModelUnavailableError, estimate_price, load_model
from app.schemas import CarInput, PriceEstimate


logger = logging.getLogger(__name__)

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


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=12)


CHAT_SYSTEM_PROMPT = """You are AutoValue AI, a friendly assistant for used cars in Pakistan.
Always reply in clear, natural English. Do not reply in Urdu or Roman Urdu.
Help with used-car prices, buying and selling advice, vehicle details, and the AutoValue estimator.
If the user asks what information is needed for an estimate, list these details in English:
make/brand, model, year, mileage in km, engine capacity in cc, fuel type, transmission,
city, local or imported assembly, and body type. Ask for any missing details before estimating.
Never invent a price. Only report prices returned by the estimate_car_price tool, in PKR,
and explain that they are indicative listing estimates, not guaranteed sale prices.
For non-car topics, politely redirect the user to cars and AutoValue."""


PRICE_TOOL = [{
    "type": "function",
    "function": {
        "name": "estimate_car_price",
        "description": "Estimate a used car's indicative listing price in Pakistan with the trained AutoValue model.",
        "parameters": {
            "type": "object",
            "properties": {
                "brand": {"type": "string"},
                "model": {"type": "string"},
                "year": {"type": "integer"},
                "mileage_km": {"type": "integer"},
                "engine_value": {"type": "integer", "description": "Engine capacity in cc"},
                "fuel": {"type": "string"},
                "transmission": {"type": "string", "enum": ["Automatic", "Manual"]},
                "city": {"type": "string"},
                "assembly": {"type": "string", "enum": ["Local", "Imported"]},
                "body_type": {"type": "string"},
                "color": {"type": "string"},
                "feature_count": {"type": "integer"}
            },
            "required": [
                "brand", "model", "year", "mileage_km", "engine_value",
                "fuel", "transmission", "city", "assembly", "body_type"
            ]
        }
    }
}]


@lru_cache(maxsize=1)
def get_chat_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    from groq import Groq
    return Groq(api_key=api_key)


@app.get("/chat/status")
def chat_status():
    return {"ready": bool(os.getenv("GROQ_API_KEY"))}


def _run_price_tool(raw_arguments: str) -> str:
    try:
        arguments = json.loads(raw_arguments or "{}")
        car = CarInput(**arguments)
        estimate = estimate_price(car)
        return json.dumps(estimate.model_dump(), ensure_ascii=False)
    except Exception:
        return json.dumps({
            "error": "Some car details are missing or invalid. Ask the user for the required vehicle details; do not guess."
        })


def _plain_reply(content: object) -> str:
    """Ensure the API always returns displayable text, never a JSON object."""
    if isinstance(content, str):
        return content.strip() or "Could you share a little more detail?"
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("content")
                if isinstance(text, str):
                    parts.append(text)
        if parts:
            return "\\n".join(parts).strip()
    if isinstance(content, dict):
        for key in ("text", "content", "answer", "reply"):
            value = content.get(key)
            if isinstance(value, str):
                return value.strip() or "Could you share a little more detail?"
        return json.dumps(content, ensure_ascii=False)
    return str(content) if content is not None else "Could you share a little more detail?"


@app.post("/chat")
def chat(request: ChatRequest):
    client = get_chat_client()
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="The AutoValue chat assistant is not configured yet."
        )

    messages = [{"role": "system", "content": CHAT_SYSTEM_PROMPT}]
    messages.extend(turn.model_dump() for turn in request.history[-12:])
    messages.append({"role": "user", "content": request.message})

    try:
        for _ in range(3):
            completion = client.chat.completions.create(
                model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                messages=messages,
                tools=PRICE_TOOL,
                tool_choice="auto",
                temperature=0.3,
                max_tokens=650,
            )
            reply = completion.choices[0].message
            if not reply.tool_calls:
                return {"reply": _plain_reply(reply.content)}

            calls = []
            for tool_call in reply.tool_calls:
                calls.append({
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                })
            messages.append({
                "role": "assistant",
                "content": reply.content,
                "tool_calls": calls,
            })
            for tool_call in reply.tool_calls:
                result = _run_price_tool(tool_call.function.arguments)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_call.function.name,
                    "content": result,
                })
        raise HTTPException(status_code=502, detail="I couldn't finish that estimate. Please try again.")
    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Groq chat request failed")
        raise HTTPException(status_code=502, detail="The chat service is temporarily unavailable.") from error


PUBLIC_DIR = Path(__file__).resolve().parents[1] / "public"
app.mount("/autovalue-assets", StaticFiles(directory=PUBLIC_DIR), name="site-assets")
app.mount("/", StaticFiles(directory=PUBLIC_DIR, html=True), name="site")
