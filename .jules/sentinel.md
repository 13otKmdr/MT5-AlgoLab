# Sentinel's Journal

## 2024-05-22 - SQL Injection in ResultsDatabase
**Vulnerability:** Found unvalidated user input (`order_by`) being interpolated directly into a SQL query in `DiscoveryEngine/database/results_db.py`. This allowed for potential SQL injection if the method were exposed to user input.
**Learning:** Even internal helper classes for database access can become vulnerabilities if they assume trusted input. The Python `sqlite3` driver's inability to parameterize `ORDER BY` clauses necessitates explicit whitelisting.
**Prevention:** Always whitelist dynamic column names in SQL queries. Never trust f-strings for query construction, even for "internal" tools.

## 2024-05-22 - Test Environment Fragility
**Vulnerability:** The test suite (`DiscoveryEngine/run_tests.py`) and module structure heavily rely on `MetaTrader5` being present, which breaks CI/CD in non-Windows environments. This makes security testing difficult.
**Prevention:** Use `unittest.mock` aggressively for external, platform-specific dependencies in test setups.
