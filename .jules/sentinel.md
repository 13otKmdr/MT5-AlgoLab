## 2026-01-24 - SQL Injection in Dynamic ORDER BY
**Vulnerability:** Found `ORDER BY {order_by}` string interpolation in `DiscoveryEngine/database/results_db.py`. This allowed injection of subqueries or arbitrary SQL via the `order_by` parameter if exposed to user input.
**Learning:** Python f-strings in SQL queries are always dangerous, even for clauses like ORDER BY that don't support standard placeholders (?).
**Prevention:** Use a whitelist of allowed values (columns) for any dynamic part of a SQL query that cannot be parameterized. Always assume "internal" methods might be exposed later.

## 2026-01-24 - Protocol Injection in Socket Client
**Vulnerability:** Found lack of input sanitization in `DiscoveryEngine/bridge/socket_client.py` where `get_custom_buffer` constructed a pipe-delimited protocol message using f-strings with user-controlled inputs (`indicator_name`, `symbol`). This allowed injecting arbitrary commands or parameters into the LogicLink protocol.
**Learning:** When constructing text-based protocols (like pipe-delimited strings), always sanitize inputs to ensure they don't contain the delimiter characters. This is "Protocol Injection".
**Prevention:** Implemented strict input validation to forbid `|`, `\n`, `\r`, and `,` in the protocol fields.
## 2026-01-24 - Protocol Injection in SocketClient
**Vulnerability:** Input fields (`indicator_name`) were directly interpolated into a pipe-delimited string protocol (`|`) without validation.
**Learning:** Even internal-facing socket bridges (Python to MT5) must validate input if that input can originate from configuration files or less trusted sources.
**Prevention:** Validate all inputs against protocol delimiters before string construction.
## 2026-01-25 - Protocol Injection in Socket Client
**Vulnerability:** Found Protocol Injection in `DiscoveryEngine/bridge/socket_client.py`. The `request` string was constructed using f-string interpolation without sanitizing inputs (`symbol`, `indicator_name`, `params`). A malicious input containing `|` could alter the message structure, potentially confusing the receiver (LogicLink EA).
**Learning:** When constructing text-based protocols with delimiters (like `|`), always validate that the data fields do not contain the delimiter.
**Prevention:** Validate inputs against a whitelist of allowed characters or a blacklist of delimiters before string interpolation. Also ensure numeric types are strictly enforced.

## 2026-01-25 - Atomic Write for State Persistence
**Vulnerability:** Found non-atomic file writing in `live/compliance_manager.py` (`open(..., 'w')`).
**Learning:** In critical financial systems, state file corruption (due to crash during write) can lead to loss of safety baselines (e.g. initial balance for drawdown checks).
**Prevention:** Implemented atomic write pattern: write to temporary file -> flush -> fsync -> atomic rename (`os.replace`).

## 2026-01-26 - Parameter Injection via Method Shadowing
**Vulnerability:** The `SocketClient` class contained two definitions of `_validate_input`. The second definition (which did NOT check for commas) silently overwrote the first (which DID check for commas). This re-introduced a Parameter Injection vulnerability where commas could be used to inject extra parameters.
**Learning:** Duplicate method definitions in Python are not syntax errors; the last one wins. This can silently revert security fixes or introduce subtle bugs.
**Prevention:** Use linters (flake8, pylint) which detect method redefinitions. Ensure security validation logic is centralized and not duplicated.

## 2026-01-27 - Command Injection Risk in Subprocess
**Vulnerability:** The `execution/run_discovery.py` script used `subprocess.run(cmd_string, shell=True)` to execute Python scripts. This creates a risk of command injection if inputs are not strictly controlled, and causes failures if paths (like `PROJECT_ROOT`) contain spaces.
**Learning:** Using `shell=True` is rarely necessary and introduces significant security and stability risks. Path handling in shell commands is fragile.
**Prevention:** Always use `subprocess.run([list, of, args], shell=False)` (default). Pass arguments as a list of strings, which avoids shell interpretation and handles spaces/special characters in paths automatically.

## 2026-01-28 - Incorrect Risk Exposure Calculation
**Vulnerability:** `ExposureManager` naively assumed all symbols were 6 characters (e.g., "EURUSD") and split them 3/3 for Base/Quote exposure. This caused non-standard symbols like "US30", "GOLD", or "BTCUSDT" to be parsed incorrectly (e.g., "US3"/"0"), leading to completely broken risk limit checks for these assets.
**Learning:** Financial logic often makes implicit assumptions about standard formats (like 6-char tickers) that fail for other asset classes (Indices, Crypto).
**Prevention:** Never assume fixed lengths for identifiers. Use explicit parsing logic that handles variable lengths, separators, and known suffixes/quotes.

## 2026-02-04 - Path Traversal in CLI Scripts
**Vulnerability:** Found `execution/download_historical_data.py` was vulnerable to path traversal via the `--symbol` argument, allowing file writes outside the intended directory.
**Learning:** Even internal CLI scripts intended for operators can be vectors for attack if wrapped by other systems or if arguments are supplied from untrusted sources.
**Prevention:** Always validate file path components using a strict allowlist or blocklist (blocking `/`, `\`, `..`, `\0`) before constructing file paths, even in scripts.

## 2026-02-04 - Test Runner Recursive Execution
**Vulnerability:** Found `tests/run_mt5_indicators_test.py` executed test logic on import. When `pytest` collected tests, it imported this script, causing recursive test execution and a premature `sys.exit`.
**Learning:** Python scripts in test directories must always wrap execution logic in `if __name__ == "__main__":` to prevent side effects during test collection.
**Prevention:** Linter rules or code review checklists should enforce `if __name__ == "__main__":` for all executable scripts, especially in test folders.

## 2026-02-04 - Import-Time Dependencies in Tests
**Vulnerability:** Found `ModuleNotFoundError` during test collection because tests imported modules that imported `MetaTrader5` or `tree_sitter` at top level.
**Learning:** Tests must be robust against missing optional dependencies during collection. `pytest` collects *all* tests, so even integration tests must be importable without their dependencies.
**Prevention:** Use `conftest.py` to mock dependencies in `sys.modules` *immediately* at top level, or wrap imports in `try...except` blocks within the test files.
