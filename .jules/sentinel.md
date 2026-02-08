## 2026-02-08 - API Input Validation
**Vulnerability:** The API allowed arbitrary strings for `category` and `symbol` in `LaunchDiscoveryRequest`, which could potentially be used for path traversal or command injection if downstream components failed to sanitize.
**Learning:** Downstream validation is good (HistoricalDataLoader), but API-level validation is essential for defense in depth. Pydantic validators are effective for this.
**Prevention:** Always validate API inputs against a strict allow-list or regex pattern, especially for fields that are used in file paths or commands.
