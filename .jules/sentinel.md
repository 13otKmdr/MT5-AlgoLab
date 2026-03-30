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

## 2026-02-16 - CORS Misconfiguration Allowing Credentialed Requests
**Vulnerability:** The web server in `web/main.py` was configured with `allow_origins=["*"]` and `allow_credentials=True`. This allows ANY website to make authenticated requests to the API, exposing users to Cross-Site Request Forgery (CSRF) and data theft if they visit a malicious site while running the app locally.
**Learning:** Defaulting to "allow all" for convenience during development is a dangerous pattern that often persists. Using `*` with `allow_credentials` is particularly risky as it bypasses standard browser protections.
**Prevention:** Use an environment variable (e.g., `ALLOWED_ORIGINS`) to configure allowed origins, and default to a safe list of local development URLs (localhost) rather than `*`.

## 2026-02-24 - Unbounded Line Length Memory Exhaustion
**Vulnerability:** The `DiscoveryRunner` accumulated output from subprocesses into memory using `readline()` without a length limit. A malicious or malfunctioning script could output an extremely long line (e.g., minified JSON or binary data), causing excessive memory consumption (DoS) as the line is read fully into memory before being processed.
**Learning:** `readline()` in Python's `asyncio` (and standard library) reads until a newline, which can be indefinitely far. Standard `deque(maxlen=N)` only limits the *count* of lines, not their *size*.
**Prevention:** Always enforce a maximum line length when reading from untrusted streams. Truncate lines that exceed a reasonable limit (e.g., 4KB) to prevent OOM.

## 2026-03-30 - Duplicate Security Validator Overriding
**Vulnerability:** The `BacktestRequest` in `web/api/strategy.py` had two methods named `validate_symbol`. The second definition did not have the `@field_validator` and actually overrode the first one in Pydantic's internal dictionary, breaking the security check to prevent path traversal in the Backtest symbol.
**Learning:** Python will quietly allow duplicate method names to be defined in a class body, overwriting the earlier definition. This can easily destroy security logic.
**Prevention:** Use linting to detect duplicate class methods and ensure validation logic is centralized.

## 2026-03-30 - Missing Rate Limiting on Discovery and Backtest Endpoints
**Vulnerability:** `RateLimitMiddleware` was missing entirely, allowing an attacker to submit an unlimited number of requests to resource-intensive endpoints like `/api/discovery/launch` and `/api/strategy/backtest`, leading to a denial of service (DoS).
**Learning:** Expensive operations (like backtests and background discovery launches) must be rate-limited per IP to prevent exhaustion of system resources.
**Prevention:** Implemented an in-memory sliding window rate limiter (`web/middleware/rate_limit.py`) limiting requests to 10 per 60 seconds per IP for sensitive endpoints. Placed it before `CORSMiddleware` so 429 errors get appropriate CORS headers.
