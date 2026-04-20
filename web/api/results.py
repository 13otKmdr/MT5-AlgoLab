"""
Results API Endpoints

API routes for querying discovery results from SQLite database.
Following pattern from execution/report_discovery_metrics.py
"""

import logging
import re
from typing import Optional, List, Dict
from datetime import datetime

from fastapi import APIRouter, HTTPException, status, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from pathlib import Path
import io
import csv

from web.services.results_service import ResultsService

logger = logging.getLogger("ResultsAPI")

# Create router
router = APIRouter(prefix="/api/results", tags=["results"])

# Global service instance (singleton)
_service: Optional[ResultsService] = None


def get_results_service() -> ResultsService:
    """
    Get or create the global ResultsService instance.

    Returns:
        ResultsService singleton instance
    """
    global _service
    if _service is None:
        _service = ResultsService()
        logger.info("Initialized ResultsService singleton")
    return _service


def sanitize_filename(name: str) -> str:
    """
    Sanitize a string to be safe for use in filenames.
    Replaces unsafe characters with underscores.

    Args:
        name: Input string to sanitize

    Returns:
        Sanitized string containing only alphanumeric, underscore, hyphen, and dot.
    """
    if not name:
        return ""
    # Replace anything that isn't alphanumeric, dot, hyphen, or underscore
    return re.sub(r"[^a-zA-Z0-9_\-\.]", "_", name)


# =============================================================================
# Request/Response Models
# =============================================================================


class StrategyResponse(BaseModel):
    """Response model for a single strategy."""

    id: int
    strategy_name: str
    symbol: str
    timeframe: str
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    average_win: Optional[float] = None
    average_loss: Optional[float] = None
    profit_factor: Optional[float] = None
    expectancy: Optional[float] = None
    edge_score: float
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    max_drawdown_pct: Optional[float] = None
    max_consecutive_wins: int
    max_consecutive_losses: int
    total_pnl: float
    trigger_indicator: str
    confirmation_indicator: Optional[str] = None
    trendline_indicator: Optional[str] = None
    trigger_parameters: Optional[Dict] = None
    confirmation_parameters: Optional[Dict] = None
    trendline_parameters: Optional[Dict] = None
    created_at: str
    updated_at: str


class StrategyListResponse(BaseModel):
    """Response model for strategy list."""

    strategies: List[StrategyResponse]
    total_count: int
    limit: int
    offset: int


class SummaryStatsResponse(BaseModel):
    """Response model for summary statistics."""

    total_strategies: int
    total_symbols: int
    total_timeframes: int
    avg_win_rate: Optional[float] = None
    avg_profit_factor: Optional[float] = None
    avg_edge_score: Optional[float] = None
    avg_trades: Optional[float] = None
    max_win_rate: Optional[float] = None
    max_profit_factor: Optional[float] = None


class FilterOptionsResponse(BaseModel):
    """Response model for filter options."""

    symbols: List[str]
    timeframes: List[str]


# =============================================================================
# API Endpoints
# =============================================================================


@router.get("", response_model=StrategyListResponse)
async def query_strategies(
    symbol: Optional[str] = Query(
        None,
        description="Filter by symbol (e.g., 'BTCF26', 'EURUSD')",
        pattern=r"^[A-Za-z0-9._-]+$",
    ),
    timeframe: Optional[str] = Query(
        None,
        description="Filter by timeframe (e.g., 'H1', 'H4', 'D1')",
        pattern=r"^(M1|M5|M15|M30|H1|H4|D1|W1|MN1)$",
    ),
    min_win_rate: Optional[float] = Query(
        None, ge=0, le=100, description="Minimum win rate (0-100)"
    ),
    min_edge_score: Optional[float] = Query(None, description="Minimum edge score"),
    min_trades: Optional[int] = Query(
        None, ge=0, description="Minimum number of trades"
    ),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    order_by: str = Query(
        "edge_score", description="Column to sort by", pattern=r"^[A-Za-z0-9_]+$"
    ),
    order_desc: bool = Query(True, description="Sort descending if True"),
):
    """
    Query discovery strategies with optional filters.

    Returns a paginated list of strategies matching the specified criteria.
    Results can be sorted by any column and filtered by symbol, timeframe,
    win rate, edge score, and trade count.

    Args:
        symbol: Filter by symbol
        timeframe: Filter by timeframe
        min_win_rate: Minimum win rate filter
        min_edge_score: Minimum edge score filter
        min_trades: Minimum trade count filter
        limit: Maximum results per page
        offset: Results to skip for pagination
        order_by: Column to sort by
        order_desc: Sort direction

    Returns:
        StrategyListResponse with strategies and pagination info

    Raises:
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        # Use context manager for database connection
        with service:
            strategies, total_count = service.get_strategies(
                symbol=symbol,
                timeframe=timeframe,
                min_win_rate=min_win_rate,
                min_edge_score=min_edge_score,
                min_trades=min_trades,
                limit=limit,
                offset=offset,
                order_by=order_by,
                order_desc=order_desc,
            )

            logger.info(
                f"Retrieved {len(strategies)} strategies (total: {total_count}) "
                f"with filters: symbol={symbol}, timeframe={timeframe}, "
                f"min_win_rate={min_win_rate}, min_edge_score={min_edge_score}"
            )

            return StrategyListResponse(
                strategies=strategies,
                total_count=total_count,
                limit=limit,
                offset=offset,
            )

    except Exception as e:
        logger.error(f"Failed to query strategies: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query strategies: {str(e)}",
        )


@router.get("/summary", response_model=SummaryStatsResponse)
async def get_summary_statistics():
    """
    Get summary statistics for all strategies.

    Returns aggregate metrics including total strategies, average performance
    metrics, and best performers across the entire database.

    Returns:
        SummaryStatsResponse with aggregate statistics

    Raises:
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        with service:
            stats = service.get_summary_stats()

            if not stats:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No statistics available",
                )

            logger.info(
                f"Retrieved summary statistics: {stats.get('total_strategies', 0)} strategies"
            )
            return SummaryStatsResponse(**stats)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get summary statistics: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get summary statistics: {str(e)}",
        )


@router.get("/filters", response_model=FilterOptionsResponse)
async def get_filter_options():
    """
    Get available filter options (symbols and timeframes).

    Returns lists of unique symbols and timeframes currently in the database,
    useful for populating dropdown filters in the UI.

    Returns:
        FilterOptionsResponse with available symbols and timeframes

    Raises:
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        with service:
            symbols = service.get_symbols()
            timeframes = service.get_timeframes()

            logger.info(
                f"Retrieved filter options: {len(symbols)} symbols, "
                f"{len(timeframes)} timeframes"
            )

            return FilterOptionsResponse(symbols=symbols, timeframes=timeframes)

    except Exception as e:
        logger.error(f"Failed to get filter options: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get filter options: {str(e)}",
        )


@router.get("/top", response_model=List[StrategyResponse])
async def get_top_strategies(
    limit: int = Query(10, ge=1, le=100, description="Maximum number of strategies"),
    order_by: str = Query(
        "edge_score", description="Column to order by", pattern=r"^[A-Za-z0-9_]+$"
    ),
    min_trades: int = Query(10, ge=0, description="Minimum number of trades"),
    symbol: Optional[str] = Query(
        None, description="Filter by symbol", pattern=r"^[A-Za-z0-9._-]+$"
    ),
    timeframe: Optional[str] = Query(
        None,
        description="Filter by timeframe",
        pattern=r"^(M1|M5|M15|M30|H1|H4|D1|W1|MN1)$",
    ),
):
    """
    Get top performing strategies.

    Returns the best strategies ranked by the specified metric (default: edge_score).
    Requires a minimum number of trades to ensure statistical significance.

    Args:
        limit: Maximum number of strategies to return
        order_by: Column to order by (edge_score, win_rate, profit_factor, etc.)
        min_trades: Minimum number of trades required
        symbol: Filter by symbol
        timeframe: Filter by timeframe

    Returns:
        List of top-performing StrategyResponse objects

    Raises:
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        with service:
            strategies = service.get_top_strategies(
                limit=limit,
                order_by=order_by,
                min_trades=min_trades,
                symbol=symbol,
                timeframe=timeframe,
            )

            logger.info(
                f"Retrieved {len(strategies)} top strategies ordered by {order_by}"
            )

            return strategies

    except Exception as e:
        logger.error(f"Failed to get top strategies: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get top strategies: {str(e)}",
        )


@router.get("/export/json")
async def export_strategies_json(
    symbol: Optional[str] = Query(
        None,
        description="Filter by symbol (e.g., 'BTCF26', 'EURUSD')",
        pattern=r"^[A-Za-z0-9._-]+$",
    ),
    timeframe: Optional[str] = Query(
        None,
        description="Filter by timeframe (e.g., 'H1', 'H4', 'D1')",
        pattern=r"^(M1|M5|M15|M30|H1|H4|D1|W1|MN1)$",
    ),
    min_win_rate: Optional[float] = Query(
        None, ge=0, le=100, description="Minimum win rate (0-100)"
    ),
    min_edge_score: Optional[float] = Query(None, description="Minimum edge score"),
    min_trades: Optional[int] = Query(
        None, ge=0, description="Minimum number of trades"
    ),
):
    """
    Export discovery strategies to JSON format.

    Returns a JSON response containing strategies matching the specified filters.
    The JSON includes all strategy metrics and indicator parameters in a structured format.

    Args:
        symbol: Filter by symbol
        timeframe: Filter by timeframe
        min_win_rate: Minimum win rate filter
        min_edge_score: Minimum edge score filter
        min_trades: Minimum trade count filter

    Returns:
        JSONResponse with strategies data and metadata

    Raises:
        HTTPException 404: If no strategies found
        HTTPException 500: If export fails
    """
    service = get_results_service()

    try:
        # Use context manager for database connection
        with service:
            # Get strategies with filters (high limit for export)
            strategies, total_count = service.get_strategies(
                symbol=symbol,
                timeframe=timeframe,
                min_win_rate=min_win_rate,
                min_edge_score=min_edge_score,
                min_trades=min_trades,
                limit=10000,
                offset=0,
                order_by="edge_score",
                order_desc=True,
            )

            if not strategies:
                logger.warning("No strategies found for JSON export")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No strategies found matching the specified filters",
                )

            # Structure the JSON response
            export_data = {
                "total_candidates": total_count,
                "exported_at": datetime.now().isoformat(),
                "filters": {
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "min_win_rate": min_win_rate,
                    "min_edge_score": min_edge_score,
                    "min_trades": min_trades,
                },
                "strategies": strategies,
            }

            logger.info(f"Exported {len(strategies)} strategies to JSON")

            return JSONResponse(content=export_data, media_type="application/json")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export JSON: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export JSON: {str(e)}",
        )


@router.get("/export/csv")
async def export_strategies_csv(
    symbol: Optional[str] = Query(
        None,
        description="Filter by symbol (e.g., 'BTCF26', 'EURUSD')",
        pattern=r"^[A-Za-z0-9._-]+$",
    ),
    timeframe: Optional[str] = Query(
        None,
        description="Filter by timeframe (e.g., 'H1', 'H4', 'D1')",
        pattern=r"^(M1|M5|M15|M30|H1|H4|D1|W1|MN1)$",
    ),
    min_win_rate: Optional[float] = Query(
        None, ge=0, le=100, description="Minimum win rate (0-100)"
    ),
    min_edge_score: Optional[float] = Query(None, description="Minimum edge score"),
    min_trades: Optional[int] = Query(
        None, ge=0, description="Minimum number of trades"
    ),
):
    """
    Export discovery strategies to CSV format.

    Returns a CSV file containing strategies matching the specified filters.
    The CSV includes all strategy metrics and indicator parameters.

    Args:
        symbol: Filter by symbol
        timeframe: Filter by timeframe
        min_win_rate: Minimum win rate filter
        min_edge_score: Minimum edge score filter
        min_trades: Minimum trade count filter

    Returns:
        StreamingResponse with CSV data and appropriate headers

    Raises:
        HTTPException 404: If no strategies found
        HTTPException 500: If export fails
    """
    service = get_results_service()

    try:
        # Use context manager for database connection
        with service:
            # Get strategies with filters (high limit for export)
            strategies, total_count = service.get_strategies(
                symbol=symbol,
                timeframe=timeframe,
                min_win_rate=min_win_rate,
                min_edge_score=min_edge_score,
                min_trades=min_trades,
                limit=10000,
                offset=0,
                order_by="edge_score",
                order_desc=True,
            )

            if not strategies:
                logger.warning("No strategies found for CSV export")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No strategies found matching the specified filters",
                )

            # Create CSV in memory
            output = io.StringIO()

            # Define CSV fieldnames
            fieldnames = [
                "id",
                "strategy_name",
                "symbol",
                "timeframe",
                "total_trades",
                "winning_trades",
                "losing_trades",
                "win_rate",
                "average_win",
                "average_loss",
                "profit_factor",
                "expectancy",
                "edge_score",
                "sharpe_ratio",
                "max_drawdown",
                "max_drawdown_pct",
                "max_consecutive_wins",
                "max_consecutive_losses",
                "total_pnl",
                "trigger_indicator",
                "confirmation_indicator",
                "trendline_indicator",
                "created_at",
                "updated_at",
            ]

            writer = csv.DictWriter(
                output, fieldnames=fieldnames, extrasaction="ignore"
            )
            writer.writeheader()

            for strategy in strategies:
                # Convert parameters to string for CSV
                row = strategy.copy()
                if row.get("trigger_parameters"):
                    row["trigger_indicator"] = (
                        f'{row["trigger_indicator"]}:{row["trigger_parameters"]}'
                    )
                if row.get("confirmation_parameters"):
                    row["confirmation_indicator"] = (
                        f'{row["confirmation_indicator"]}:{row["confirmation_parameters"]}'
                    )
                if row.get("trendline_parameters"):
                    row["trendline_indicator"] = (
                        f'{row["trendline_indicator"]}:{row["trendline_parameters"]}'
                    )

                writer.writerow(row)

            # Prepare response
            csv_data = output.getvalue()
            output.close()

            # Generate filename with timestamp and filters
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filters = []
            if symbol:
                filters.append(sanitize_filename(symbol))
            if timeframe:
                filters.append(sanitize_filename(timeframe))
            filter_suffix = "_".join(filters) if filters else "all"
            filename = f"strategies_{filter_suffix}_{timestamp}.csv"

            logger.info(f"Exported {len(strategies)} strategies to CSV")

            return StreamingResponse(
                io.StringIO(csv_data),
                media_type="text/csv",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export CSV: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to export CSV: {str(e)}",
        )


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy_by_id(strategy_id: int):
    """
    Get a single strategy by ID.

    Args:
        strategy_id: Strategy ID

    Returns:
        StrategyResponse with full strategy details

    Raises:
        HTTPException 404: If strategy not found
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        with service:
            strategy = service.get_strategy_by_id(strategy_id)

            if not strategy:
                logger.warning(f"Strategy not found: {strategy_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Strategy {strategy_id} not found",
                )

            logger.info(
                f"Retrieved strategy {strategy_id}: {strategy.get('strategy_name')}"
            )
            return StrategyResponse(**strategy)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get strategy by ID: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get strategy: {str(e)}",
        )


@router.get("/{strategy_id}/trades")
async def get_strategy_trades(strategy_id: int):
    """
    Get all trades for a specific strategy.

    Args:
        strategy_id: Strategy ID

    Returns:
        List of trade dictionaries with entry/exit details

    Raises:
        HTTPException 404: If strategy not found
        HTTPException 500: If database query fails
    """
    service = get_results_service()

    try:
        with service:
            # First verify strategy exists
            strategy = service.get_strategy_by_id(strategy_id)
            if not strategy:
                logger.warning(f"Strategy not found: {strategy_id}")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Strategy {strategy_id} not found",
                )

            # Get trades
            trades = service.get_strategy_trades(strategy_id)

            logger.info(f"Retrieved {len(trades)} trades for strategy {strategy_id}")
            return {
                "strategy_id": strategy_id,
                "strategy_name": strategy.get("strategy_name"),
                "total_trades": len(trades),
                "trades": trades,
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get strategy trades: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get trades: {str(e)}",
        )
