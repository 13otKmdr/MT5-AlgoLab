"""
Pydantic models for discovery configuration.

Based on DiscoveryEngine/config/28pair_discovery.json structure.
"""

from typing import List, Union, Any, Dict
from pydantic import BaseModel, Field, validator


class TriggerConfig(BaseModel):
    """Configuration for trigger signal generation."""

    signal_type: str = Field(
        ...,
        description="Type of signal: 'cross_zero', 'cross_level', etc."
    )
    threshold: float = Field(
        default=0.0,
        description="Threshold value for signal generation"
    )


class ConfirmationConfig(BaseModel):
    """Configuration for confirmation signal generation."""

    confirmation_type: str = Field(
        ...,
        description="Type of confirmation: 'threshold', 'cross', etc."
    )
    threshold: float = Field(
        default=0.0,
        description="Threshold value for confirmation"
    )


class IndicatorConfig(BaseModel):
    """
    Base indicator configuration.

    Used for both triggers and confirmations with different config types.
    """

    name: str = Field(
        ...,
        description="Indicator name (e.g., 'RSI', 'MACD', 'CCI')"
    )
    parameters: List[Union[int, float]] = Field(
        ...,
        description="Indicator parameters (e.g., [14] for RSI period)"
    )
    buffer_index: int = Field(
        default=0,
        description="Buffer index for multi-buffer indicators"
    )
    config: Union[TriggerConfig, ConfirmationConfig, Dict[str, Any]] = Field(
        ...,
        description="Indicator-specific configuration"
    )


class DiscoveryConfig(BaseModel):
    """
    Complete discovery configuration matching DiscoveryEngine JSON format.

    Example:
        {
            "description": "My Discovery Run",
            "symbols": ["EURUSD", "GBPUSD"],
            "timeframe": "H1",
            "triggers": [...],
            "confirmations": [...]
        }
    """

    description: str = Field(
        default="Discovery Configuration",
        description="Human-readable description of this configuration"
    )
    mt5_host: str = Field(
        default="localhost",
        description="MT5 terminal host address"
    )
    mt5_port: int = Field(
        default=5555,
        description="MT5 terminal port"
    )
    timeout: int = Field(
        default=5000,
        description="MT5 communication timeout in milliseconds"
    )
    lookforward_candles: int = Field(
        default=10,
        description="Number of candles to look forward for signal validation"
    )
    min_samples: int = Field(
        default=20,
        description="Minimum number of samples required for statistical validity"
    )
    min_win_rate: float = Field(
        default=0.45,
        ge=0.0,
        le=1.0,
        description="Minimum win rate threshold (0.0-1.0)"
    )
    min_edge_score: float = Field(
        default=0.3,
        ge=0.0,
        description="Minimum edge score threshold"
    )
    symbols: List[str] = Field(
        ...,
        min_items=1,
        description="List of trading symbols (e.g., ['EURUSD', 'GBPUSD'])"
    )
    timeframe: str = Field(
        ...,
        description="Timeframe for analysis (e.g., 'H1', 'H4', 'D1')"
    )
    triggers: List[IndicatorConfig] = Field(
        default_factory=list,
        description="List of trigger indicators to test"
    )
    confirmations: List[IndicatorConfig] = Field(
        default_factory=list,
        description="List of confirmation indicators to test"
    )

    @validator("timeframe")
    def validate_timeframe(cls, v):
        """Validate timeframe is in expected format."""
        valid_timeframes = ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1"]
        if v not in valid_timeframes:
            raise ValueError(
                f"Timeframe must be one of {valid_timeframes}, got '{v}'"
            )
        return v

    @validator("symbols")
    def validate_symbols(cls, v):
        """Ensure symbols list is not empty."""
        if not v:
            raise ValueError("Symbols list cannot be empty")
        return v

    class Config:
        """Pydantic model configuration."""

        json_schema_extra = {
            "example": {
                "description": "Crypto Discovery H1",
                "symbols": ["BTCF26"],
                "timeframe": "H1",
                "mt5_host": "localhost",
                "mt5_port": 5555,
                "timeout": 5000,
                "lookforward_candles": 10,
                "min_samples": 20,
                "min_win_rate": 0.45,
                "min_edge_score": 0.3,
                "triggers": [
                    {
                        "name": "RSI",
                        "parameters": [14],
                        "buffer_index": 0,
                        "config": {
                            "signal_type": "cross_level",
                            "threshold": 50.0
                        }
                    }
                ],
                "confirmations": [
                    {
                        "name": "CCI",
                        "parameters": [20],
                        "buffer_index": 0,
                        "config": {
                            "confirmation_type": "threshold",
                            "threshold": 0.0
                        }
                    }
                ]
            }
        }
