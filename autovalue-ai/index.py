"""Standalone Vercel entrypoint for AutoValue AI."""
from fastapi import FastAPI

from app.main import app as autovalue_app


app = FastAPI(title="AutoValue AI")
app.mount("/api/autovalue", autovalue_app, name="autovalue-api")
app.mount("/", autovalue_app, name="autovalue-site")
