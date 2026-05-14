import os

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, chat, documents

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ReNote RAG API",
    description="Upload documents and chat with them using RAG",
    version="1.0.0",
)

app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(chat.router, prefix="/api")


@app.get("/")
def health_check():
    return {"status": "ok", "service": "ReNote RAG API"}
