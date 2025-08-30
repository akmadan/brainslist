from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from routers.router import router
from utils.db_connection import init_db_connection, close_db_connection, health_check
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app instance
app = FastAPI(
    title="BrainsList API",
    description="A FastAPI application for BrainsList",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize database connection on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database connection on app startup."""
    try:
        init_db_connection()
        logger.info("Application startup completed successfully")
    except Exception as e:
        logger.error(f"Failed to start application: {str(e)}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on app shutdown."""
    try:
        close_db_connection()
        logger.info("Application shutdown completed successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {str(e)}")


app.include_router(router=router)


# Health check endpoint
@app.get("/api/health")
async def health_check_endpoint():
    """Health check endpoint with database status."""
    db_status = "connected" if health_check() else "disconnected"

    return {"status": "healthy", "message": "API is running", "database": db_status}


# Run the application
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
