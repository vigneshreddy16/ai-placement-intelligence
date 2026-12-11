"""Vercel FastAPI entrypoint re-exporting the ASGI application."""
from app.main import app

__all__ = ["app"]
