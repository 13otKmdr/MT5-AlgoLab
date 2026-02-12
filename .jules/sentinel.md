## 2026-02-27 - Web API Security Hardening
**Vulnerability:** Overly permissive CORS (`allow_origins=["*"]`) and missing input validation on API endpoints.
**Learning:** Default configurations in web frameworks (like allowing all origins for dev) often persist into production-like environments if not explicitly secured.
**Prevention:** Use environment variables for security configs (e.g., `ALLOWED_ORIGINS`). Enforce strict schema validation (Pydantic regex/whitelists) at the API boundary, even for internal tools.
