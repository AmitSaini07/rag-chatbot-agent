import time
from fastapi import APIRouter

from src.utils.config import settings
from src.utils.token_tracker import token_tracker

router = APIRouter()

@router.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "time": time.time(),
        "token_usage": token_tracker.totals.__dict__,
    }