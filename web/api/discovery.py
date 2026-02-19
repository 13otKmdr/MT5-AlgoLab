"""
Discovery API Endpoints

API routes for launching and managing discovery runs.
Following pattern from execution/run_discovery.py
"""

import logging
from typing import Optional, List, Dict
from datetime import datetime
import re

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from web.services.discovery_runner import DiscoveryRunner, RunStatus, MaxConcurrentRunsError

logger = logging.getLogger("DiscoveryAPI")

# Create router
router = APIRouter(
    prefix="/api/discovery",
    tags=["discovery"]
)

# Global runner instance (singleton)
_runner: Optional[DiscoveryRunner] = None


def get_discovery_runner() -> DiscoveryRunner:
    """
    Get or create the global DiscoveryRunner instance.

    Returns:
        DiscoveryRunner singleton instance
    """
    global _runner
    if _runner is None:
        _runner = DiscoveryRunner()
        logger.info("Initialized DiscoveryRunner singleton")
    return _runner


# =============================================================================
# Request/Response Models
# =============================================================================

VALID_CATEGORIES = [
    'test', 'crypto', 'commodities', 'indices',
    'spot_fx_tier1', 'spot_fx_tier2',
    'spot_fx_tier3', 'spot_fx_tier4'
]

class LaunchDiscoveryRequest(BaseModel):
    """
    Request model for launching a discovery run.

    Example:
        {
            "category": "crypto",
            "timeframe": "H1",
            "run_backtest": false
        }
    """
    category: Optional[str] = Field(
        None,
        description="Discovery category (crypto, commodities, indices, spot_fx_tier1, etc.)"
    )
    symbol: Optional[str] = Field(
        None,
        description="Single symbol to analyze (alternative to category)"
    )
    timeframe: str = Field(
        "H1",
        description="Timeframe for analysis (M1, M5, M15, M30, H1, H4, D1, W1, MN1)"
    )
    run_backtest: bool = Field(
        False,
        description="Whether to run Strategy Factory backtest after discovery"
    )

    @field_validator('category')
    @classmethod
    def validate_category(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_CATEGORIES:
            raise ValueError(f"Invalid category '{v}'. Must be one of: {', '.join(VALID_CATEGORIES)}")
        return v

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            # Check for path traversal attempts
            if '..' in v or '/' in v or '\\' in v:
                raise ValueError("Symbol contains invalid characters")

            # Allow alphanumeric, dots, underscores, hyphens
            # Must start with alphanumeric
            if not re.match(r'^[A-Za-z0-9][A-Za-z0-9._-]*$', v):
                raise ValueError("Symbol must contain only alphanumeric characters, dots, underscores, or hyphens")
        return v

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "category": "crypto",
                    "timeframe": "H1",
                    "run_backtest": False
                },
                {
                    "symbol": "BTCF26.sim",
                    "timeframe": "H4",
                    "run_backtest": True
                }
            ]
        }


class LaunchDiscoveryResponse(BaseModel):
    """Response model for launch endpoint."""
    run_id: str = Field(..., description="Unique identifier for this run")
    status: str = Field(..., description="Initial status of the run")
    message: str = Field(..., description="Human-readable message")
    category: Optional[str] = Field(None, description="Category being processed")
    symbol: Optional[str] = Field(None, description="Symbol being processed")
    timeframe: str = Field(..., description="Timeframe being used")


class DiscoveryStatusResponse(BaseModel):
    """Response model for status endpoint."""
    run_id: str
    category: Optional[str]
    symbol: Optional[str]
    timeframe: str
    run_backtest: bool
    status: str
    start_time: Optional[str]
    end_time: Optional[str]
    exit_code: Optional[int]
    error_message: Optional[str]


class DiscoveryListResponse(BaseModel):
    """Response model for listing runs."""
    runs: List[Dict]
    count: int


# =============================================================================
# API Endpoints
# =============================================================================

@router.post("/launch", response_model=LaunchDiscoveryResponse, status_code=status.HTTP_202_ACCEPTED)
async def launch_discovery(request: LaunchDiscoveryRequest):
    """
    Launch a new discovery run as a background process.

    This endpoint starts a discovery run asynchronously. The run will execute
    in the background and can be monitored using the /status endpoint.

    Args:
        request: Discovery configuration (category or symbol required)

    Returns:
        LaunchDiscoveryResponse with run_id for tracking

    Raises:
        HTTPException 400: If validation fails
        HTTPException 500: If discovery script not found or launch fails
    """
    # Validation: must provide either category or symbol
    if not request.category and not request.symbol:
        logger.warning("Launch attempt without category or symbol")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must provide either 'category' or 'symbol' parameter"
        )

    # Validate timeframe format (basic check)
    valid_timeframes = ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1"]
    if request.timeframe not in valid_timeframes:
        logger.warning(f"Invalid timeframe: {request.timeframe}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid timeframe '{request.timeframe}'. Must be one of: {', '.join(valid_timeframes)}"
        )

    try:
        # Get runner instance
        runner = get_discovery_runner()

        # Launch discovery
        logger.info(
            f"Launching discovery: category={request.category}, "
            f"symbol={request.symbol}, timeframe={request.timeframe}, "
            f"run_backtest={request.run_backtest}"
        )

        run_id = await runner.start_discovery(
            category=request.category,
            symbol=request.symbol,
            timeframe=request.timeframe,
            run_backtest=request.run_backtest,
        )

        # Build response
        target = request.category or request.symbol
        response = LaunchDiscoveryResponse(
            run_id=run_id,
            status=RunStatus.PENDING.value,
            message=f"Discovery run '{run_id}' launched for {target} {request.timeframe}",
            category=request.category,
            symbol=request.symbol,
            timeframe=request.timeframe
        )

        logger.info(f"Discovery launched successfully: {run_id}")
        return response

    except ValueError as e:
        # Validation errors from runner
        logger.error(f"Validation error launching discovery: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except FileNotFoundError as e:
        # Discovery script not found
        logger.error(f"Discovery script not found: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Discovery script not found. Ensure execution/run_discovery.py exists."
        )

    except MaxConcurrentRunsError as e:
        # Concurrency limit reached
        logger.warning(f"Discovery launch rejected due to concurrency limit: {e}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )

    except Exception as e:
        # Unexpected errors
        logger.error(f"Unexpected error launching discovery: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to launch discovery: {str(e)}"
        )


@router.get("/status/{run_id}", response_model=DiscoveryStatusResponse)
async def get_discovery_status(run_id: str):
    """
    Get status of a discovery run.

    Args:
        run_id: Unique run identifier

    Returns:
        DiscoveryStatusResponse with current run status

    Raises:
        HTTPException 404: If run_id not found
    """
    runner = get_discovery_runner()
    status_dict = runner.get_status(run_id)

    if status_dict is None:
        logger.warning(f"Status requested for unknown run_id: {run_id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found"
        )

    return DiscoveryStatusResponse(**status_dict)


@router.get("/runs", response_model=DiscoveryListResponse)
async def list_discovery_runs(status: Optional[str] = None):
    """
    List all discovery runs, optionally filtered by status.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        DiscoveryListResponse with list of runs
    """
    runner = get_discovery_runner()

    # Validate status filter if provided
    filter_status = None
    if status:
        try:
            filter_status = RunStatus(status)
        except ValueError:
            valid_statuses = [s.value for s in RunStatus]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status '{status}'. Must be one of: {', '.join(valid_statuses)}"
            )

    runs = runner.list_runs(status=filter_status)

    return DiscoveryListResponse(
        runs=runs,
        count=len(runs)
    )


@router.get("/output/{run_id}")
async def get_discovery_output(run_id: str, last_n: Optional[int] = None):
    """
    Get output from a discovery run.

    Args:
        run_id: Unique run identifier
        last_n: Return only last N lines (optional, returns all if not specified)

    Returns:
        Dictionary with stdout and stderr

    Raises:
        HTTPException 404: If run_id not found
    """
    runner = get_discovery_runner()
    output = runner.get_output(run_id, last_n=last_n)

    if output is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found"
        )

    return output


@router.delete("/runs/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_discovery_run(run_id: str):
    """
    Cancel a running discovery run.

    Args:
        run_id: Unique run identifier

    Raises:
        HTTPException 404: If run_id not found
        HTTPException 400: If run cannot be cancelled
    """
    runner = get_discovery_runner()

    # Check if run exists first
    status_dict = runner.get_status(run_id)
    if status_dict is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found"
        )

    # Attempt cancellation
    success = await runner.cancel_run(run_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Run '{run_id}' cannot be cancelled (may have already completed)"
        )

    logger.info(f"Cancelled discovery run: {run_id}")

    # Return 204 No Content on success
    return None


@router.get("/progress/{run_id}")
async def get_discovery_progress(run_id: str):
    """
    Get real-time progress update for a discovery run.

    Args:
        run_id: Unique run identifier

    Returns:
        Dictionary with current progress details

    Raises:
        HTTPException 404: If run_id not found
    """
    runner = get_discovery_runner()

    # Check if run exists
    status_dict = runner.get_status(run_id)
    if status_dict is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found"
        )

    # Get progress update
    progress = runner.get_progress(run_id)

    if progress is None:
        # Progress may not be initialized yet
        return {
            "run_id": run_id,
            "message": "Progress monitoring not yet initialized",
            "current_stage": "initializing",
            "overall_progress": 0.0,
            "stage_progress": 0.0,
        }

    return progress

