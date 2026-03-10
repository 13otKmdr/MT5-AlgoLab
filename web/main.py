"""
FastAPI Application - Web-Based Discovery Interface

Main application entry point for the NNFX discovery web interface.
"""
import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional
import os

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from web.middleware.security_headers import SecurityHeadersMiddleware
from web.middleware.rate_limit import RateLimitMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

# Import API routers
from web.api.discovery import router as discovery_router
from web.api.results import router as results_router
from web.api.strategy import router as strategy_router
from web.services.progress_monitor import ProgressMonitor, DiscoveryStage

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DiscoveryWebAPI")

# Global progress monitor instance (singleton)
_progress_monitor: Optional[ProgressMonitor] = None


def get_progress_monitor() -> ProgressMonitor:
    """
    Get or create the global ProgressMonitor instance.

    Returns:
        ProgressMonitor singleton instance
    """
    global _progress_monitor
    if _progress_monitor is None:
        _progress_monitor = ProgressMonitor()
        logger.info("Initialized ProgressMonitor singleton")
    return _progress_monitor

# Create FastAPI application
app = FastAPI(
    title="MT5-AlgoLab Discovery Interface",
    description="Web interface for NNFX strategy discovery and backtesting",
    version="0.2.0"
)

# Configure CORS
# Read allowed origins from environment variable, default to common local development ports
ALLOWED_ORIGINS_ENV = os.getenv("ALLOWED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173,http://localhost:3000")
if ALLOWED_ORIGINS_ENV == "*":
    logger.warning("CORS configured to allow ALL origins (*). This is insecure for production.")
    allow_origins = ["*"]
else:
    allow_origins = [origin.strip() for origin in ALLOWED_ORIGINS_ENV.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# Add security headers
app.add_middleware(SecurityHeadersMiddleware)

# Add rate limiting for sensitive endpoints
app.add_middleware(
    RateLimitMiddleware,
    limit=10,  # 10 requests
    window=60, # per 60 seconds
    protected_routes=["/api/discovery/launch", "/api/strategy/backtest"]
)

# Mount static files directory
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    logger.info(f"Static files mounted from {static_dir}")
else:
    logger.warning(f"Static directory not found: {static_dir}")

# Configure Jinja2 templates
templates_dir = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=str(templates_dir))
logger.info(f"Templates configured from {templates_dir}")

# Include API routers
app.include_router(discovery_router)
app.include_router(results_router)
app.include_router(strategy_router)
logger.info("API routers registered (discovery, results, strategy)")


# =============================================================================
# WebSocket Endpoints
# =============================================================================

@app.websocket("/ws/progress")
async def websocket_progress(
    websocket: WebSocket,
    run_id: Optional[str] = Query(None, description="Run ID to monitor. If not provided, monitors all runs.")
):
    """
    WebSocket endpoint for real-time progress streaming.

    Clients can connect to this endpoint to receive real-time progress updates
    for discovery runs. If run_id is provided, only updates for that specific run
    are sent. Otherwise, updates for all active runs are broadcast.

    Connection URL:
        ws://localhost:8000/ws/progress?run_id={run_id}

    Args:
        websocket: WebSocket connection instance
        run_id: Optional run ID to filter updates

    Example:
        # Connect to specific run
        ws = new WebSocket("ws://localhost:8000/ws/progress?run_id=abc123")

        # Connect to all runs
        ws = new WebSocket("ws://localhost:8000/ws/progress")
    """
    # Accept connection
    await websocket.accept()
    logger.info(f"WebSocket progress connection established: run_id={run_id}")

    monitor = get_progress_monitor()

    try:
        # Send initial connection confirmation
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "run_id": run_id,
            "message": "WebSocket connection established for progress monitoring"
        })

        # Keep connection alive and send progress updates
        while True:
            try:
                # Get progress update for the specified run (or all runs if None)
                if run_id:
                    # Monitor specific run
                    update = monitor.get_progress_update(run_id)

                    if update:
                        await websocket.send_json({
                            "type": "progress",
                            "data": update.to_dict()
                        })

                        # Check if run completed or failed
                        if update.current_stage in [DiscoveryStage.COMPLETED, DiscoveryStage.FAILED]:
                            logger.info(f"Run {run_id} reached {update.current_stage.value}, closing WebSocket")
                            await websocket.send_json({
                                "type": "complete",
                                "run_id": run_id,
                                "status": update.current_stage.value,
                                "message": f"Run {update.current_stage.value}"
                            })
                            break
                else:
                    # Monitor all runs - would need to track multiple runs
                    # For now, send a message indicating specific run_id is needed
                    await websocket.send_json({
                        "type": "info",
                        "message": "Please provide a run_id query parameter to monitor a specific run"
                    })
                    break

                # Wait before next poll (avoid overwhelming the client)
                await asyncio.sleep(0.5)

            except asyncio.CancelledError:
                logger.info(f"WebSocket connection cancelled for run_id={run_id}")
                break

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for run_id={run_id}")

    except Exception as e:
        logger.error(f"WebSocket error for run_id={run_id}: {e}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"Error in progress monitoring: {str(e)}"
            })
        except Exception:
            pass  # Connection may already be closed

    finally:
        # Clean up
        logger.info(f"WebSocket connection closed for run_id={run_id}")
        try:
            await websocket.close()
        except Exception:
            pass  # Connection may already be closed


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
async def root(request: Request):
    """
    Root endpoint - serves the main web interface.

    Args:
        request: FastAPI Request object

    Returns:
        HTML template with the discovery interface
    """
    return templates.TemplateResponse("index.html", {"request": request})


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting FastAPI server...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
