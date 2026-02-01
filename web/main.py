"""
FastAPI Application - Web-Based Discovery Interface

Main application entry point for the NNFX discovery web interface.
"""
import logging
from datetime import datetime
from typing import Dict

from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DiscoveryWebAPI")

# Create FastAPI application
app = FastAPI(
    title="MT5-AlgoLab Discovery Interface",
    description="Web interface for NNFX strategy discovery and backtesting",
    version="0.1.0"
)


@app.get("/health")
async def health_check() -> Dict[str, str]:
    """
    Health check endpoint.

    Returns:
        Dict containing status and timestamp
    """
    logger.info("Health check requested")
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "discovery-api"
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """
    Root endpoint.

    Returns:
        Basic API information
    """
    return {
        "name": "MT5-AlgoLab Discovery API",
        "version": "0.1.0",
        "status": "running"
    }


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting FastAPI server...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
