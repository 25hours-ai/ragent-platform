from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import api_router, chat_legacy_router
from app.core.database import Base, engine
from app.core.logger import get_logger
from app.core.middleware import LoggingMiddleware

logger = get_logger(service="main")


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def create_app() -> FastAPI:
    application = FastAPI(
        title="RAGent-Platform REST API",
        description="A RAG + Agent powered knowledge assistant",
        version="0.1.0",
    )

    application.add_middleware(LoggingMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.on_event("startup")
    async def startup_event():
        await init_db()
        logger.info("Application startup completed")

    @application.get("/")
    def read_root():
        return {
            "message": "Welcome to RAGent-Platform!",
            "docs": "Visit /docs for API documentation",
            "health": "Visit /health for health check",
        }

    @application.get("/health")
    async def health_check():
        return {"status": "ok"}

    application.include_router(api_router, prefix="/api")
    application.include_router(chat_legacy_router, tags=["chat-legacy"])

    static_dir = Path(__file__).parent / "static" / "dist"
    if static_dir.is_dir():
        application.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

    return application


app = create_app()
