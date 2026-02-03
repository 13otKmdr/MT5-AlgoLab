# Portfolio Rebalancing System

Standard Operating Procedure for automated portfolio rebalancing based on strategy performance, correlation analysis, and risk constraints.

## Overview

Portfolio rebalancing automatically adjusts strategy allocation weights to optimize portfolio performance while managing risk. The system considers:

- **Strategy Performance**: Win rate, profit factor, Sharpe ratio, drawdown
- **Correlation Analysis**: Identifies concentration risk from correlated strategies
- **Risk Constraints**: Enforces maximum allocation limits and diversification requirements
- **Transaction Costs**: Minimizes unnecessary trading by using minimum change thresholds

The rebalancing engine calculates optimal allocations, provides detailed recommendations, and can automatically apply changes to portfolio configurations with full audit trail logging.

## Key Concepts

### Rebalancing Triggers

| Trigger Type | Description | Use Case |
|--------------|-------------|----------|
| **Manual** | User-initiated rebalancing | Ad-hoc portfolio review |
| **Scheduled** | Time-based (weekly, monthly, etc.) | Regular portfolio maintenance |
| **Threshold** | Performance-based trigger | When strategies drift outside bounds |
| **Correlation Shift** | Correlation structure changes | Market regime changes |

### Performance Metrics Used

| Metric | Description | Scoring |
|--------|-------------|---------|
| **Win Rate** | Percentage of profitable trades | 60% weight in score |
| **Profit Factor** | Gross profit / gross loss | 30% weight in score |
| **Sharpe Ratio** | Risk-adjusted returns | 10% weight in score |
| **Max Drawdown** | Largest peak-to-trough decline | Penalty up to 20% |
| **Trade Count** | Sample size confidence | Confidence adjustment |

### Risk Constraints

| Constraint | Default | Purpose |
|------------|---------|---------|
| `min_weight_change` | 5% | Minimum change to trigger rebalancing |
| `max_single_strategy_weight` | 30% | Maximum allocation to one strategy |
| `correlation_penalty_weight` | 0.2 (20%) | Influence of correlation on weights |
| `performance_weight` | 0.8 (80%) | Influence of performance on weights |
| `min_trades_for_rebalance` | 20 | Minimum trades before including strategy |

## Architecture

### Components

1. **RebalancingEngine** (`StrategyFactory/risk/rebalancing_engine.py`)
   - Core optimization algorithm
   - Calculates optimal weights based on performance and correlation
   - Enforces risk constraints and cost minimization

2. **CorrelationAnalyzer** (`StrategyFactory/risk/correlation_analyzer.py`)
   - Calculates correlation matrices between strategies
   - Supports Pearson and Spearman correlation methods
   - Identifies highly correlated strategy pairs

3. **RebalanceLogger** (`StrategyFactory/risk/rebalance_logging.py`)
   - Audit trail for all rebalancing operations
   - JSON export for compliance reporting
   - Detailed logging with rationale and risk metrics

4. **PortfolioRebalancer** (`execution/rebalance_portfolio.py`)
   - CLI orchestration script
   - Loads portfolio configs and fetches strategy metrics
   - Applies rebalancing recommendations with backup

### Data Flow

```
Portfolio Config → Strategy Metrics
                          ↓
              Correlation Analyzer (optional)
                          ↓
              Rebalancing Engine
                          ↓
         Rebalance Recommendation
                          ↓
              Rebalance Logger
                          ↓
         Apply to Config (if approved)
```

### Recommendation Structure

```python
RebalanceRecommendation:
  - portfolio_id: Portfolio identifier
  - rebalance_type: Trigger type (manual, scheduled, etc.)
  - timestamp: ISO timestamp of analysis
  - total_strategies: Total strategies in portfolio
  - strategies_adjusted: Number requiring adjustment
  - allocations: List of StrategyAllocation with:
    - strategy_id: Strategy identifier
    - symbol: Trading symbol
    - current_weight: Current allocation (0.0 to 1.0)
    - target_weight: Proposed allocation (0.0 to 1.0)
    - weight_change: Change amount
    - performance_score: Composite performance score
    - rationale: Explanation for this allocation
  - correlation_adjustments: Correlation-based adjustments
  - risk_metrics: Portfolio-level risk metrics
  - rationale: Overall explanation
  - estimated_cost: Transaction cost as % of portfolio
```

## Usage Examples

### Basic Rebalancing (Dry Run)

```bash
# Show recommendations without applying changes
python execution/rebalance_portfolio.py \
    --config examples/portfolio_config_with_rebalancing.json
```

### Execute Rebalancing

```bash
# Apply rebalancing recommendations to config
python execution/rebalance_portfolio.py \
    --config examples/portfolio_config_with_rebalancing.json \
    --execute
```

### Scheduled Rebalancing

```bash
# Run with scheduled trigger type
python execution/rebalance_portfolio.py \
    --config my_portfolio.json \
    --trigger scheduled \
    --execute
```

### Export Audit Report

```bash
# Export audit trail for compliance
python execution/rebalance_portfolio.py \
    --config my_portfolio.json \
    --export-audit
```

### Programmatic Usage

```python
from StrategyFactory.risk.rebalancing_engine import (
    RebalancingEngine,
    RebalanceTrigger
)
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer

# Initialize engine
engine = RebalancingEngine(
    min_weight_change=0.05,
    max_single_strategy_weight=0.30,
    correlation_penalty_weight=0.2,
    performance_weight=0.8,
    min_trades_for_rebalance=20
)

# Define strategies
strategies = [
    {
        'strategy_id': 'strat_1',
        'symbol': 'EURUSD',
        'enabled': True,
        'metrics': {
            'win_rate': 0.65,
            'profit_factor': 2.0,
            'sharpe_ratio': 1.5,
            'max_drawdown': 0.08,
            'total_trades': 100
        }
    },
    {
        'strategy_id': 'strat_2',
        'symbol': 'GBPUSD',
        'enabled': True,
        'metrics': {
            'win_rate': 0.55,
            'profit_factor': 1.5,
            'sharpe_ratio': 1.0,
            'max_drawdown': 0.12,
            'total_trades': 80
        }
    }
]

# Optional: Calculate correlation matrix
analyzer = CorrelationAnalyzer()
# correlation_matrix = analyzer.calculate_correlation_matrix(strategy_data)

# Calculate optimal weights
recommendation = engine.calculate_optimal_weights(
    strategies=strategies,
    correlation_matrix=None,  # Omit if not available
    current_weights=None,     # Omit for equal initial weights
    trigger=RebalanceTrigger.MANUAL
)

# Display recommendation
print(recommendation.get_summary())

# Check if should rebalance
if engine.should_rebalance(recommendation):
    print("Rebalancing recommended")
    # Apply to config
    # updated_config = engine.apply_rebalancing(recommendation, portfolio_config)
```

### With Correlation Analysis

```python
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer

# Prepare strategy performance data
strategy_data = {
    1: [
        {"date": "2024-01-01", "total_pnl": 100},
        {"date": "2024-01-02", "total_pnl": -50},
        # ... more data points
    ],
    2: [
        {"date": "2024-01-01", "total_pnl": 80},
        {"date": "2024-01-02", "total_pnl": -30},
        # ... more data points
    ]
}

# Calculate correlation matrix
analyzer = CorrelationAnalyzer()
correlation_matrix = analyzer.calculate_correlation_matrix(
    strategy_data=strategy_data,
    method="pearson",
    metric="total_pnl"
)

# Use correlation matrix in rebalancing
recommendation = engine.calculate_optimal_weights(
    strategies=strategies,
    correlation_matrix=correlation_matrix,
    trigger=RebalanceTrigger.SCHEDULED
)

# View correlation adjustments
print(recommendation.correlation_adjustments)
# Output: {'strat_1': -0.15, 'strat_2': 0.0}
# Negative = reduce weight due to correlation
```

### Audit Trail Logging

```python
from StrategyFactory.risk.rebalance_logging import RebalanceLogger

# Initialize logger
logger = RebalanceLogger(log_dir="output/rebalancing_logs")

# Log recommendation
logger.log_rebalance_recommendation(
    recommendation=recommendation.__dict__,
    portfolio_config=portfolio_config
)

# Log execution
logger.log_rebalance_execution(
    portfolio_id="my_portfolio",
    executed=True,
    executed_by="system",
    notes="Applied 3 strategy adjustments"
)

# Export audit report
audit_file = logger.export_audit_report(
    portfolio_id="my_portfolio",
    start_date="2024-01-01",
    end_date="2024-01-31"
)

# Get recent rebalancing operations
recent = logger.get_recent_rebalances(
    portfolio_id="my_portfolio",
    days=30
)
```

## Configuration Guide

### Portfolio Configuration

Add rebalancing settings to your portfolio config JSON:

```json
{
  "strategy_name": "My_Portfolio",
  "description": "Example portfolio with rebalancing",
  "rebalancing": {
    "enabled": true,
    "trigger_type": "scheduled",
    "interval_hours": 168,
    "min_weight_change": 0.05,
    "max_single_strategy_weight": 0.15,
    "correlation_penalty_weight": 0.3,
    "performance_weight": 0.7,
    "min_trades_for_rebalance": 10,
    "log_dir": "output/rebalancing_logs"
  },
  "strategies": [
    {
      "symbol": "EURUSD",
      "timeframe": "H1",
      "trigger": {...},
      "confirmation": {...},
      "baseline": {...},
      "volume": {...},
      "exit": {...},
      "risk": {...},
      "enabled": true
    }
  ]
}
```

### Rebalancing Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enabled` | boolean | `false` | Enable automated rebalancing |
| `trigger_type` | string | `"manual"` | Trigger type: `manual`, `scheduled`, `threshold` |
| `interval_hours` | integer | `168` | For scheduled triggers: hours between rebalancing |
| `min_weight_change` | float | `0.05` | Minimum change to trigger rebalancing (5%) |
| `max_single_strategy_weight` | float | `0.30` | Maximum allocation to single strategy (30%) |
| `correlation_penalty_weight` | float | `0.2` | Correlation influence (0.0 to 1.0) |
| `performance_weight` | float | `0.8` | Performance influence (0.0 to 1.0) |
| `min_trades_for_rebalance` | integer | `20` | Minimum trades before adjusting |
| `log_dir` | string | `"output/rebalancing_logs"` | Audit log directory |

**Important:** `correlation_penalty_weight` + `performance_weight` should sum to 1.0. If they don't, the system will normalize them automatically.

### Performance Score Calculation

The engine uses a weighted composite score:

```
Performance Score =
    (Win Score × 0.6) +
    (Profit Score × 0.3) +
    (Sharpe Score × 0.1) -
    (Drawdown Penalty × 0.2)

Where:
    Win Score = max(0, (win_rate - 0.5) × 2)
    Profit Score = min((profit_factor - 1.0) / 2.0, 1.0) if PF > 1.0
                  max(0, profit_factor - 1.0) × 2 if PF < 1.0
    Sharpe Score = min(sharpe_ratio / 2.0, 1.0)
    Drawdown Penalty = min(max_drawdown / 0.20, 1.0)

Final Score = Performance Score × Confidence
Confidence = min(total_trades / min_trades, 1.0)
```

## Integration Examples

### Integration with Strategy Factory

The rebalancing system integrates with StrategyFactory's backtesting results:

```python
# After backtest completes
backtest_results = {
    'EURUSD_0': {
        'win_rate': 0.62,
        'profit_factor': 1.9,
        'sharpe_ratio': 1.4,
        'max_drawdown': 0.09,
        'total_trades': 124
    },
    'GBPUSD_1': {
        'win_rate': 0.58,
        'profit_factor': 1.7,
        'sharpe_ratio': 1.2,
        'max_drawdown': 0.11,
        'total_trades': 98
    }
}

# Convert to rebalancing format
strategies = []
for strat_id, metrics in backtest_results.items():
    strategies.append({
        'strategy_id': strat_id,
        'symbol': strat_id.split('_')[0],
        'metrics': metrics,
        'enabled': True
    })

# Run rebalancing
recommendation = engine.calculate_optimal_weights(strategies)
```

### Scheduled Rebalancing with Cron

Set up automated rebalancing using cron:

```bash
# Add to crontab (crontab -e)
# Rebalance every Sunday at midnight
0 0 * * 0 cd /path/to/MT5-AlgoLab && python execution/rebalance_portfolio.py --config production/portfolio.json --trigger scheduled --execute >> logs/cron_rebalance.log 2>&1
```

### Integration with Live Trading

```python
from execution.rebalance_portfolio import PortfolioRebalancer

# In live trading loop
def on_new_bar():
    # Check if rebalancing needed
    if should_rebalance():
        rebalancer = PortfolioRebalancer(
            config_path="live_portfolio.json",
            trigger_type="threshold",
            dry_run=False  # Actually apply changes
        )
        recommendation = rebalancer.run_rebalancing()

        if recommendation:
            notify_trader(f"Rebalancing applied: {recommendation.get_summary()}")
```

## Risk Metrics Explained

### Herfindahl-Hirschman Index (HHI)

Measures portfolio concentration:

```
HHI = sum(weight_i^2 for all strategies)

Interpretation:
- HHI < 0.10: Well diversified
- HHI 0.10-0.18: Moderate concentration
- HHI > 0.18: High concentration
- HHI > 0.40: Excessive concentration (rebalancing blocked)
```

### Effective Number of Strategies

```
Effective N = 1 / HHI

Examples:
- 4 strategies at 25% each: HHI = 0.25, Effective N = 4.0
- 1 strategy at 100%: HHI = 1.0, Effective N = 1.0
- 10 strategies at 10% each: HHI = 0.10, Effective N = 10.0
```

### Correlation Risk

```
Average Correlation = mean(abs(corr_ij) for all pairs)

Risk Levels:
- avg_corr < 0.5: Low concentration risk
- avg_corr 0.5-0.7: Medium concentration risk
- avg_corr > 0.7: High concentration risk
```

## CLI Reference

### rebalance_portfolio.py

```
usage: rebalance_portfolio.py [-h] --config CONFIG
                              [--trigger {manual,scheduled,threshold}]
                              [--execute] [--output-dir OUTPUT_DIR]
                              [--export-audit]

options:
  --config PATH
        Path to portfolio configuration JSON file (required)

  --trigger {manual,scheduled,threshold}
        Type of rebalancing trigger (default: manual)

  --execute
        Execute rebalancing by modifying config file.
        Default is dry-run mode (show recommendations only)

  --output-dir PATH
        Directory for output reports and logs
        (default: output/rebalancing)

  --export-audit
        Export audit report of recent rebalancing operations
```

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Error (see logs for details) |

## Output Files

### Rebalancing Report

Location: `output/rebalancing/rebalancing_report_YYYYMMDD_HHMMSS.md`

```markdown
# Portfolio Rebalancing Report

**Generated:** 2026-02-02 14:30:00
**Portfolio:** Discovery_Portfolio_H1
**Trigger:** scheduled

## Summary
- **Strategies Analyzed:** 5
- **Strategies Adjusted:** 3
- **Estimated Cost:** 0.80%

## Allocation Changes
| Strategy | Symbol | Current | Target | Change | Score | Rationale |
|----------|--------|---------|--------|--------|-------|-----------|
| EURUSD_0 | EURUSD | 20.00% | 28.00% | +8.00% | 0.650 | Excellent performance (score: 0.65) |
| GBPUSD_1 | GBPUSD | 20.00% | 12.00% | -8.00% | 0.320 | Moderate performance (score: 0.32) |
...
```

### Audit Log

Location: `output/rebalancing_logs/rebalancing_YYYY-MM-DD.log`

```
2026-02-02 14:30:00 - RebalanceLogger - INFO - ================================================================================
2026-02-02 14:30:00 - RebalanceLogger - INFO - REBALANCING RECOMMENDATION: Discovery_Portfolio_H1
2026-02-02 14:30:00 - RebalanceLogger - INFO - Trigger: scheduled
2026-02-02 14:30:00 - RebalanceLogger - INFO - Strategies: 3/5 adjusted
...
```

### Audit Report (JSON)

Location: `output/rebalancing_logs/audit_report_{portfolio_id}_{timestamp}.json`

```json
{
  "portfolio_id": "Discovery_Portfolio_H1",
  "export_timestamp": "2026-02-02T14:30:00",
  "date_range": {
    "start": "2026-01-01",
    "end": "2026-02-02"
  },
  "total_entries": 45,
  "entries": [
    {
      "timestamp": "2026-02-02 14:30:00",
      "message": "REBALANCING RECOMMENDATION: Discovery_Portfolio_H1"
    }
  ]
}
```

## Best Practices

### 1. Performance Data Quality

- Ensure minimum trade count before rebalancing (default: 20)
- Use consistent metrics across all strategies
- Update metrics regularly (daily/weekly)
- Handle missing metrics gracefully (use defaults)

### 2. Correlation Analysis

- Use at least 30 data points for correlation calculation
- Calculate correlations over relevant time period (e.g., last 3 months)
- Re-calculate correlations periodically (monthly)
- Be aware that correlations can change during market stress

### 3. Risk Management

- Set appropriate `max_single_strategy_weight` (15-30% typical)
- Use `min_weight_change` to prevent excessive trading (5-10%)
- Monitor HHI to ensure diversification (target: < 0.18)
- Review correlation adjustments for unexpected patterns

### 4. Transaction Cost Control

- Higher `min_weight_change` reduces trading frequency
- Dry run first to review recommendations before executing
- Monitor estimated costs (should be < 2% of portfolio)
- Consider market conditions before executing

### 5. Audit and Compliance

- Always maintain audit trail (use RebalanceLogger)
- Export audit reports regularly for compliance
- Document rebalancing rationale for each change
- Keep backup of original configs before modifications

### 6. Testing and Validation

- Test with dry-run mode before live execution
- Verify weights sum to 1.0 after rebalancing
- Check risk metrics are within acceptable ranges
- Review correlation adjustments for sanity

## Troubleshooting

### Common Issues

**Issue**: No strategies adjusted despite performance differences
```
Strategies adjusted: 0
```
**Solutions**:
1. Check `min_weight_change` threshold (may be too high)
2. Verify strategy metrics are different enough
3. Ensure sufficient trade count (above `min_trades_for_rebalance`)
4. Review current weights (may already be optimal)

**Issue**: Rebalancing blocked by risk constraints
```
WARNING: Rebalancing would result in excessive concentration: HHI=0.45
```
**Solutions**:
1. Lower `max_single_strategy_weight` parameter
2. Increase number of strategies in portfolio
3. Check if one strategy is dominating performance scores
4. Manually intervene if appropriate

**Issue**: High estimated transaction costs
```
Estimated Cost: 3.5% > 2%
```
**Solutions**:
1. Increase `min_weight_change` threshold
2. Run less frequent rebalancing (longer intervals)
3. Review if all adjustments are necessary
4. Consider partial rebalancing (only extreme changes)

**Issue**: Correlation matrix not available
```
WARNING: Correlation matrix not available (placeholder implementation)
```
**Solutions**:
1. Ensure strategy performance data has date field
2. Verify minimum 30 data points per strategy
3. Check that metric field exists in data (e.g., `total_pnl`)
4. Use `method="spearman"` if data is not normally distributed

**Issue**: Weights don't sum to 1.0
```
Total weight: 0.98 (expected 1.0)
```
**Solutions**:
1. Check for disabled strategies (weight = 0)
2. Verify normalization in `_optimize_weights`
3. Ensure all strategies are included in allocation
4. Round to 5 decimal places for display

### Debug Commands

```bash
# Test rebalancing engine directly
python -c "
from StrategyFactory.risk.rebalancing_engine import RebalancingEngine
engine = RebalancingEngine()
print('Min weight change:', engine.min_weight_change)
print('Max single weight:', engine.max_single_weight)
"

# Validate correlation matrix
python -c "
from StrategyFactory.risk.correlation_analyzer import CorrelationAnalyzer
analyzer = CorrelationAnalyzer()
print('Analyzer initialized:', analyzer is not None)
"

# Check audit logs
ls -lh output/rebalancing_logs/

# Export audit report manually
python -c "
from StrategyFactory.risk.rebalance_logging import RebalanceLogger
logger = RebalanceLogger()
file = logger.export_audit_report('my_portfolio')
print('Audit report:', file)
"
```

### Validation Checklist

Before deploying rebalancing to production:

- [ ] All strategies have sufficient trade history (> min_trades)
- [ ] Correlation matrix calculates successfully (if used)
- [ ] Risk metrics are within acceptable ranges
- [ ] Estimated transaction costs are reasonable (< 2%)
- [ ] Weights sum to 1.0 (within rounding error)
- [ ] Audit trail is configured and working
- [ ] Dry-run mode produces expected results
- [ ] Backup strategy for original configs
- [ ] Rollback procedure documented
- [ ] Monitoring and alerting configured

## References

- **Implementation**: `StrategyFactory/risk/rebalancing_engine.py`
- **Correlation**: `StrategyFactory/risk/correlation_analyzer.py`
- **Logging**: `StrategyFactory/risk/rebalance_logging.py`
- **CLI**: `execution/rebalance_portfolio.py`
- **Unit Tests**: `tests/test_rebalancing_engine.py`
- **Integration Tests**: `tests/integration/test_portfolio_rebalancing.py`
- **Example Config**: `examples/portfolio_config_with_rebalancing.json`

## Related Documentation

- [Symbol Normalization System](symbol_normalization.md) - Multi-broker symbol handling
- [Portfolio Executor](../execution/portfolio_executor.py) - Portfolio execution engine
- [Risk Management](../StrategyFactory/risk/exposure_manager.py) - Currency exposure limits
- [Discovery Engine](../DiscoveryEngine/) - Strategy discovery pipeline

## Version History

### 2026-02-02: Initial Release
- Implemented core rebalancing engine
- Added correlation analysis support
- Created audit trail logging
- Integrated with portfolio configurations
- Added CLI orchestration script
- Comprehensive unit and integration tests
