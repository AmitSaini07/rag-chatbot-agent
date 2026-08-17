import os
import uvicorn
from fastapi import FastAPI
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from apscheduler.schedulers.background import BackgroundScheduler

from src.utils.logger import get_logger
from src.utils.config import settings
from src.core.session_manager import session_manager
from src.endpoints import health, chatbot, document, session

logger = get_logger(__name__)
scheduler = BackgroundScheduler()

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(session_manager.cleanup_expired, "interval", minutes=30)
    scheduler.start()
    logger.info(
        "RAG Chatbot backend started. LLM=%s Embeddings=%s",
        settings.LLM_PROVIDER,
        settings.EMBEDDING_PROVIDER,
    )
    yield
    scheduler.shutdown(wait=False)

def create_app():
    app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(session.router)
    app.include_router(document.router)
    app.include_router(chatbot.router)

    if os.path.isdir(FRONTEND_DIR):
        app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    else:
        logger.warning(
            "Frontend directory not found at '%s'; static UI will not be served.",
            chatbot.FRONTEND_DIR,
        )

    return app
    
app = create_app()

if __name__ == "__main__":
    uvicorn.run("src.main:app", host=settings.HOST, port=settings.PORT, reload=False)
