import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from backend.database.connection import init_db
from backend.api.endpoints import router as api_router
from backend.utils.logger import get_logger

load_dotenv()
logger = get_logger()

# Create application
app = FastAPI(
    title="AI-Powered Invoice Processing Automation",
    description="Automates invoice extraction, validation, DB persistence, and RPA trigger flows.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production dashboard host
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API router
app.include_router(api_router, prefix="/api")

@app.on_event("startup")
def on_startup():
    """
    Triggers on FastAPI application startup.
    Runs database migrations / tables creation.
    """
    logger.info("Application starting: Initializing database connection...")
    try:
        init_db()
        logger.info("Database: Connection established and tables initialized successfully.")
    except Exception as e:
        logger.critical(f"Database: Failed to initialize tables: {str(e)}")
        raise e

@app.get("/")
def read_root():
    return {
        "status": "Running",
        "service": "AI-Invoice-Processing-Automation",
        "documentation": "/docs"
    }

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", 8000))
    logger.info(f"Server starting on http://{host}:{port}")
    uvicorn.run("backend.main:app", host=host, port=port, reload=True)
