"""HTTP access to the SAL'AD PULSE keyed API."""
import os
import time

import httpx

DEFAULT_BASE = "https://altpulse.pro/pro/v1"
UA = "pulse-mcp-client/0.1.0"
RETRY_STATUSES = {429, 502, 503, 504}
MAX_WAIT = 30


HINTS = {
    "no_key": "Set PULSE_API_KEY. Keys: https://altpulse.pro/#/connect",
    "bad_key": "Check PULSE_API_KEY: the key is invalid or revoked.",
    "plan_required": "Use a free endpoint (pulse_catalog shows tier) or upgrade the plan.",
    "not_found": "Check the id: get_rating lists asset ids.",
}


class PulseError(ValueError):
    """An error answer of the API. `code` is the machine-readable code, e.g. 'plan_required'."""

    def __init__(self, message: str, status: int, code: str = ""):
        text = "%s (HTTP %d%s)" % (message, status, ", " + code if code else "")
        if code in HINTS:
            text += ". " + HINTS[code]
        super().__init__(text)
        self.status = status
        self.code = code

    @classmethod
    def from_response(cls, response: httpx.Response) -> "PulseError":
        try:
            body = response.json()
        except ValueError:
            body = {}
        error = body.get("error") if isinstance(body, dict) else None
        if isinstance(error, dict):
            return cls(error.get("message") or "API error", response.status_code, error.get("code") or "")
        detail = body.get("detail") if isinstance(body, dict) else None
        return cls(detail if isinstance(detail, str) else "API error", response.status_code)


def env_number(name: str, default: float, minimum: float, maximum: float) -> float:
    """Read a numeric setting from the environment and reject nonsense early."""
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ValueError("%s must be a number, got %r" % (name, raw)) from None
    if not minimum <= value <= maximum:
        raise ValueError("%s must be between %g and %g" % (name, minimum, maximum))
    return value


class PulseClient:
    """One logical request per call, repeated only when that is safe. `transport` exists for tests."""

    def __init__(self, key: str | None = None, base: str | None = None, timeout: float | None = None,
                 transport: httpx.BaseTransport | None = None, max_retries: int | None = None, sleep=time.sleep):
        if timeout is None:
            timeout = env_number("PULSE_TIMEOUT", 45, 1, 300)
        if max_retries is None:
            max_retries = int(env_number("PULSE_MAX_RETRIES", 2, 0, 5))
        self.timeout = timeout
        self.max_retries = max_retries
        self.limits: dict = {}
        self._catalog: list | None = None
        self._catalog_at = 0.0
        self.catalog_ttl = 600.0
        self._clock = time.monotonic
        self._sleep = sleep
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
            r = self._get_with_retries(self.base + path, clean, headers)
        self.limits.update(read_limits(r))
        if r.status_code >= 400:
            raise PulseError.from_response(r)
        return r.json()

    def catalog(self) -> list:
        """The public endpoint catalog. Kept for `catalog_ttl` seconds: it changes rarely."""
        if self._catalog is None or self._clock() - self._catalog_at > self.catalog_ttl:
            self._catalog = self.request("/catalog", auth=False)
            self._catalog_at = self._clock()
        return self._catalog

    def _get_with_retries(self, url: str, params: dict, headers: dict) -> httpx.Response:
        """GET is safe to repeat: retry network failures and gateway errors with a growing pause."""
        attempt = 0
        while True:
            pause = 2 ** attempt
            try:
                response = self._http.get(url, params=params, headers=headers)
            except httpx.TransportError:
                if attempt >= self.max_retries:
                    raise
            else:
                if response.status_code not in RETRY_STATUSES or attempt >= self.max_retries:
                    return response
                asked = retry_after(response)
                if asked is not None:
                    if asked > MAX_WAIT:
                        return response  # a long limit: report it instead of hanging the agent
                    pause = asked
            self._sleep(pause)
            attempt += 1


LIMIT_HEADERS = {
    "x-plan": "plan",
    "x-ratelimit-limit-minute": "per_minute",
    "x-ratelimit-remaining-minute": "per_minute_remaining",
    "x-quota-month": "month",
    "x-quota-remaining": "month_remaining",
}


def read_limits(response: httpx.Response) -> dict:
    """Plan and quota numbers that the keyed API sends with every answer."""
    out = {}
    for header, name in LIMIT_HEADERS.items():
        value = response.headers.get(header)
        if value is not None:
            out[name] = int(value) if value.isdigit() else value
    return out


def retry_after(response: httpx.Response) -> int | None:
    """Seconds from the Retry-After header, or None when it is missing or not a number."""
    value = response.headers.get("retry-after", "")
    return int(value) if value.isdigit() else None
