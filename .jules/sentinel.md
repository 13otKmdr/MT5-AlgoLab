## 2026-01-24 - SQL Injection in Dynamic ORDER BY
**Vulnerability:** Found `ORDER BY {order_by}` string interpolation in `DiscoveryEngine/database/results_db.py`. This allowed injection of subqueries or arbitrary SQL via the `order_by` parameter if exposed to user input.
**Learning:** Python f-strings in SQL queries are always dangerous, even for clauses like ORDER BY that don't support standard placeholders (?).
**Prevention:** Use a whitelist of allowed values (columns) for any dynamic part of a SQL query that cannot be parameterized. Always assume "internal" methods might be exposed later.

## 2026-01-24 - Protocol Injection in Socket Client
**Vulnerability:** Found lack of input sanitization in `DiscoveryEngine/bridge/socket_client.py` where `get_custom_buffer` constructed a pipe-delimited protocol message using f-strings with user-controlled inputs (`indicator_name`, `symbol`). This allowed injecting arbitrary commands or parameters into the LogicLink protocol.
**Learning:** When constructing text-based protocols (like pipe-delimited strings), always sanitize inputs to ensure they don't contain the delimiter characters. This is "Protocol Injection".
**Prevention:** Implemented strict input validation to forbid `|`, `\n`, `\r`, and `,` in the protocol fields.
