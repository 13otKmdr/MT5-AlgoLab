## 2026-01-24 - SQL Injection in Dynamic ORDER BY
**Vulnerability:** Found `ORDER BY {order_by}` string interpolation in `DiscoveryEngine/database/results_db.py`. This allowed injection of subqueries or arbitrary SQL via the `order_by` parameter if exposed to user input.
**Learning:** Python f-strings in SQL queries are always dangerous, even for clauses like ORDER BY that don't support standard placeholders (?).
**Prevention:** Use a whitelist of allowed values (columns) for any dynamic part of a SQL query that cannot be parameterized. Always assume "internal" methods might be exposed later.

## 2026-01-24 - Protocol Injection in SocketClient
**Vulnerability:** Input fields (`indicator_name`) were directly interpolated into a pipe-delimited string protocol (`|`) without validation.
**Learning:** Even internal-facing socket bridges (Python to MT5) must validate input if that input can originate from configuration files or less trusted sources.
**Prevention:** Validate all inputs against protocol delimiters before string construction.
