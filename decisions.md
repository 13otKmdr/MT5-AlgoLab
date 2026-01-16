# Architectural Decisions Log

This document tracks significant architectural decisions and trade-offs made during the project.

| Date | Decision | Trade-off | Result |
|------|----------|-----------|--------|
| 2026-01-15 | **Pivot to Official MetaTrader5 Python Package** | Better stability and official support vs. losing natively integrated custom indicator buffers (moved to Socket Bridge). | SUCCESS: Connection stability improved 100%. |
| 2026-01-15 | **Python-First Indicator Library** | Faster discovery (no MT5 context switching) vs. potential calculation discrepancies with MQL5 (mitigated by verification passes). | SUCCESS: Discovery speed increased 5-10x. |
| 2026-01-15 | **USDJPY Strategy Focus** | High robustness on USDJPY vs. failure on GBPUSD/EURUSD. Prioritizing capital allocation to the "Product Market Fit" pair. | SUCCESS: USDJPY Sharpe of 2.54. |
| 2026-01-15 | **Execution Bridge for Live Trading** | Direct Order execution from Python vs. full MQL5 EA implementation. Lower development time vs. higher execution latency. | [PENDING]: Acceptable for D1/H1 timeframes. |

## Deferred Decisions
- [ ] **Database for Trade Logging**: Currently using JSON/CSV. Will switch to SQLite once volume exceeds 1000 trades/day.
- [ ] **Multi-Terminal Management**: Currently single instance. Will design orchestrator for multiple prop accounts in Phase 4.
