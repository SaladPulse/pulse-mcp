"""HTTP access to the SAL'AD PULSE keyed API."""
import os

import httpx

DEFAULT_BASE = "https://altpulse.pro/pro/v1"
UA = "pulse-mcp-client/0.1.0"


class PulseClient:
    """One HTTPS request per call. `transport` exists for tests."""

    def __init__(self, key: str | None = None, base: str | None = None, timeout: float = 45,
                 transport: httpx.BaseTransport | None = None):
        self.key = (key if key is not None else os.environ.get("PULSE_API_KEY", "")).strip()
        self.base = (base or os.environ.get("PULSE_BASE") or DEFAULT_BASE).rstrip("/")
        self._http = httpx.Client(timeout=timeout, transport=transport)

    def request(self, path: str, params: dict | None = None, auth: bool = True, method: str = "GET"):
        headers = {"User-Agent": UA, "X-Pulse-Client": "mcp-stdio"}
        if auth:
            if not self.key:
                raise ValueError("PULSE_API_KEY is not set. Get a key: https://altpulse.pro/#/connect")
            headers["Authorization"] = "Bearer " + self.key
        clean = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
        if method == "POST":
            r = self._http.post(self.base + path, json=clean, headers=headers)
        else:
            r = self._http.get(self.base + path, params=clean, headers=headers)
        if r.status_code >= 400:
            try:
                msg = r.json().get("error", {}).get("message", "")
            except Exception:
                msg = ""
            raise ValueError("%s (HTTP %d)" % (msg or "API error", r.status_code))
        return r.json()
