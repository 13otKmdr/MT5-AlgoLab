"""
Strategy Builder API Endpoints

API routes for building and running custom strategy backtests.
"""

import logging
import re
from typing import Optional, List, Dict
from datetime import datetime
import re

from fastapi import APIRouter, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger("StrategyAPI")

# Create router
router = APIRouter(prefix="/api/strategy", tags=["strategy"])


# =============================================================================
# Request/Response Models
# =============================================================================


class IndicatorParam(BaseModel):
    """Indicator parameter"""

    name: str
    value: float | int


class IndicatorConfig(BaseModel):
    """Indicator configuration"""

    name: str
    params: List[float | int] = []
    signal_type: str = "cross_zero"
    threshold: float = 0.0


class RiskConfig(BaseModel):
    """Risk management configuration"""

    atr_multiplier: float = Field(1.5, description="ATR multiplier for SL/TP")
    max_hold: int = Field(50, description="Maximum candles to hold position")
    initial_balance: float = Field(10000, description="Starting balance")
    lot_size: float = Field(0.01, description="Fixed lot size")
    risk_pct: Optional[float] = Field(
        None, description="Risk % per trade (overrides lot_size)"
    )


class BacktestRequest(BaseModel):
    """Request model for running a backtest"""

    symbol: str = Field(..., description="Symbol to backtest (e.g., EURUSD, BTCUSD)")
    timeframe: str = Field(
        "H1", description="Timeframe (M1, M5, M15, M30, H1, H4, D1, W1)"
    )
    bars: int = Field(500, description="Number of bars to backtest (max 1000)")

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        """Validate symbol to prevent path traversal and injection."""
        if ".." in v or "/" in v or "\\" in v:
            raise ValueError("Symbol contains invalid characters")

        # Allow alphanumeric, dots, underscores, hyphens
        # Must start with alphanumeric
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", v):
            raise ValueError(
                "Symbol must contain only alphanumeric characters, dots, underscores, or hyphens"
            )
        return v

    trigger: IndicatorConfig = Field(
        default_factory=lambda: IndicatorConfig(name="RSI", params=[14]),
        description="Trigger indicator (C1)",
    )
    confirmation: IndicatorConfig = Field(
        default_factory=lambda: IndicatorConfig(name="CCI", params=[14]),
        description="Confirmation indicator (C2)",
    )
    baseline: IndicatorConfig = Field(
        default_factory=lambda: IndicatorConfig(name="EMA", params=[200]),
        description="Baseline indicator",
    )
    volume: IndicatorConfig = Field(
        default_factory=lambda: IndicatorConfig(
            name="VolumeOscillator", params=[5, 10]
        ),
        description="Volume indicator",
    )
    exit: Optional[IndicatorConfig] = Field(
        default=None, description="Exit indicator (optional, defaults to TRIX)"
    )
    risk: RiskConfig = Field(
        default_factory=RiskConfig, description="Risk management settings"
    )

    @field_validator("symbol")
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        # Check for path traversal attempts
        if ".." in v or "/" in v or "\\" in v:
            raise ValueError("Symbol contains invalid characters")

        # Allow alphanumeric, dots, underscores, hyphens
        # Must start with alphanumeric
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", v):
            raise ValueError(
                "Symbol must contain only alphanumeric characters, dots, underscores, or hyphens"
            )
        return v

    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "symbol": "EURUSD",
                    "timeframe": "H1",
                    "bars": 500,
                    "trigger": {
                        "name": "RSI",
                        "params": [14],
                        "signal_type": "cross_zero",
                    },
                    "confirmation": {
                        "name": "CCI",
                        "params": [14],
                        "signal_type": "cross_zero",
                    },
                    "baseline": {"name": "EMA", "params": [200]},
                    "volume": {
                        "name": "VolumeOscillator",
                        "params": [5, 10],
                        "signal_type": "threshold",
                        "threshold": 0,
                    },
                    "risk": {
                        "atr_multiplier": 1.5,
                        "max_hold": 50,
                        "initial_balance": 10000,
                        "lot_size": 0.01,
                    },
                }
            ]
        }


class BacktestResponse(BaseModel):
    """Response model for backtest results"""

    success: bool
    symbol: Optional[str] = None
    timeframe: Optional[str] = None
    bars: Optional[int] = None
    strategy: Optional[Dict] = None
    results: Optional[Dict] = None
    metrics: Optional[Dict] = None
    trades: Optional[List[Dict]] = None
    error: Optional[str] = None


class IndicatorInfo(BaseModel):
    """Indicator information"""

    name: str
    params: List[Dict]
    signal_type: Optional[str] = None
    threshold: Optional[float] = None


class IndicatorsResponse(BaseModel):
    """Response model for available indicators"""

    trigger: List[IndicatorInfo]
    confirmation: List[IndicatorInfo]
    baseline: List[IndicatorInfo]
    volume: List[IndicatorInfo]
    exit: List[IndicatorInfo]


class SymbolInfo(BaseModel):
    """Symbol information"""

    symbol: str
    yfinance: str
    category: str


class SymbolsResponse(BaseModel):
    """Response model for available symbols"""

    symbols: List[SymbolInfo]
    categories: List[str]


# =============================================================================
# API Endpoints
# =============================================================================


@router.get("/indicators", response_model=IndicatorsResponse)
async def get_indicators():
    """
    Get available indicators by category.

    Returns all indicators that can be used in strategy building,
    organized by their role (trigger, confirmation, baseline, volume, exit).
    """
    from web.services.strategy_builder import StrategyBuilderService

    try:
        indicators = StrategyBuilderService.get_indicators()

        return IndicatorsResponse(
            trigger=[IndicatorInfo(**i) for i in indicators.get("trigger", [])],
            confirmation=[
                IndicatorInfo(**i) for i in indicators.get("confirmation", [])
            ],
            baseline=[IndicatorInfo(**i) for i in indicators.get("baseline", [])],
            volume=[IndicatorInfo(**i) for i in indicators.get("volume", [])],
            exit=[IndicatorInfo(**i) for i in indicators.get("exit", [])],
        )
    except Exception as e:
        logger.error(f"Error getting indicators: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving indicators.",
        )


@router.get("/symbols", response_model=SymbolsResponse)
async def get_symbols():
    """
    Get available symbols for backtesting.

    Returns symbols that can be backtested via yfinance data.
    """
    from web.services.strategy_builder import StrategyBuilderService

    try:
        symbols = StrategyBuilderService.get_symbols()
        categories = list(set(s["category"] for s in symbols))

        return SymbolsResponse(
            symbols=[SymbolInfo(**s) for s in symbols],
            categories=sorted(categories),
        )
    except Exception as e:
        logger.error(f"Error getting symbols: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving symbols.",
        )


@router.post("/backtest", response_model=BacktestResponse)
async def run_backtest(request: BacktestRequest):
    """
    Run a backtest with custom indicator configuration.

    This endpoint runs a full NNFX-style backtest with the specified
    indicators and risk parameters.

    Note: Intraday timeframes (M1-H4) are limited to 730 days of history
    due to yfinance API limitations.
    """
    from web.services.strategy_builder import StrategyBuilderService

    # Validate bars
    if request.bars > 1000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Maximum bars is 1000"
        )

    # Validate timeframe
    valid_timeframes = ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1"]
    if request.timeframe not in valid_timeframes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid timeframe. Must be one of: {', '.join(valid_timeframes)}",
        )

    try:
        # Build config
        config = {
            "symbol": request.symbol,
            "timeframe": request.timeframe,
            "bars": request.bars,
            "trigger": {
                "name": request.trigger.name,
                "params": request.trigger.params,
                "signal_type": request.trigger.signal_type,
                "threshold": request.trigger.threshold,
            },
            "confirmation": {
                "name": request.confirmation.name,
                "params": request.confirmation.params,
                "signal_type": request.confirmation.signal_type,
                "threshold": request.confirmation.threshold,
            },
            "baseline": {
                "name": request.baseline.name,
                "params": request.baseline.params,
            },
            "volume": {
                "name": request.volume.name,
                "params": request.volume.params,
                "signal_type": request.volume.signal_type,
                "threshold": request.volume.threshold,
            },
            "risk": {
                "atr_multiplier": request.risk.atr_multiplier,
                "max_hold": request.risk.max_hold,
                "initial_balance": request.risk.initial_balance,
                "lot_size": request.risk.lot_size,
                "risk_pct": request.risk.risk_pct,
            },
        }

        # Add exit if provided
        if request.exit:
            config["exit"] = {
                "name": request.exit.name,
                "params": request.exit.params,
                "signal_type": request.exit.signal_type,
                "threshold": request.exit.threshold,
            }

        # Run backtest
        logger.info(f"Running backtest: {request.symbol} {request.timeframe}")
        result = StrategyBuilderService.run_backtest(config)

        return BacktestResponse(**result)

    except Exception as e:
        logger.error(f"Backtest error: {e}", exc_info=True)
        return BacktestResponse(
            success=False,
            error="An internal error occurred during backtesting.",
        )
