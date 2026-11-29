import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


ROOT = Path(__file__).resolve().parent
AUTOVALUE_ROOT = ROOT / "autovalue-ai"
AUTOVALUE_PUBLIC = AUTOVALUE_ROOT / "public"
sys.path.insert(0, str(AUTOVALUE_ROOT))

from app.main import app as autovalue_app  # noqa: E402


app = FastAPI(title="Portfolio and AutoValue AI")


@app.get("/autovalue-ai", include_in_schema=False)
def autovalue_page():
    return FileResponse(AUTOVALUE_PUBLIC / "index.html")


app.mount("/autovalue-assets", StaticFiles(directory=AUTOVALUE_PUBLIC), name="autovalue-assets")
app.mount("/api/autovalue", autovalue_app, name="autovalue-api")
app.mount("/", StaticFiles(directory=ROOT, html=True), name="portfolio")
