"""Local stdio MCP server for the SAL'AD PULSE keyed API (https://altpulse.pro/pro/v1).

Every tool call is one HTTPS request with your key. Nothing is stored or logged here.
Env: PULSE_API_KEY (required), PULSE_BASE (optional, default https://altpulse.pro/pro/v1).
"""
import json
import os
import re
import sys
from urllib.parse import quote

import logging

import httpx
from mcp.server.fastmcp import FastMCP

logging.getLogger("httpx").setLevel(logging.WARNING)
BASE = os.environ.get("PULSE_BASE", "https://altpulse.pro/pro/v1").rstrip("/")
UA = "pulse-mcp-client/0.1.0"

mcp = FastMCP(
    "pulse",
    instructions=(
        "SAL'AD PULSE: crypto market attention indices (who the market is talking about, 0-100). "
        "Start with get_overview, then get_rating or get_discussed. For anything else call "
        "pulse_catalog to list endpoints and pulse_call to run one. Free keys: overview, rating, "
        "asset card, discussed, indices, narratives, segments, L1 networks, events, AI market. "
        "Credit the data as 'SAL'AD PULSE, altpulse.pro'. Not financial advice."
    ),
)


def _key() -> str:
    k = os.environ.get("PULSE_API_KEY", "").strip()
    if not k:
        raise ValueError("PULSE_API_KEY is not set. Get a key: https://altpulse.pro/#/connect")
    return k


def _get(path: str, params: dict | None = None, auth: bool = True, method: str = "GET"):
    headers = {"User-Agent": UA, "X-Pulse-Client": "mcp-stdio"}
    if auth:
        headers["Authorization"] = "Bearer " + _key()
    clean = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
    if method == "POST":
        r = httpx.post(BASE + path, json=clean, headers=headers, timeout=45)
    else:
        r = httpx.get(BASE + path, params=clean, headers=headers, timeout=45)
    if r.status_code >= 400:
        try:
            msg = r.json().get("error", {}).get("message", "")
        except Exception:
            msg = ""
        raise ValueError("%s (HTTP %d)" % (msg or "API error", r.status_code))
    return r.json()


def _cut(x, n):
    if isinstance(x, list):
        return [_cut(i, n) for i in x[:n]]
    if isinstance(x, dict):
        return {k: _cut(v, n) for k, v in x.items()}
    return x


def _fit(res, limit=60000):
    """Keep answers small enough for an agent context: cut long lists and say so. Always returns a dict."""
    if isinstance(res, list):
        res = {"items": res}
    n = 200
    while len(json.dumps(res, ensure_ascii=False)) > limit and n > 1:
        n //= 2
        res_cut = _cut(res, n)
        if len(json.dumps(res_cut, ensure_ascii=False)) <= limit or n == 1:
            note = "lists cut to %d items; narrow the query for the full data" % n
            res_cut["_truncated"] = note
            return res_cut
    return res


@mcp.tool()
def get_overview() -> dict:
    """Market overview: Social Index (0-100), Fear & Greed, total market cap, BTC dominance, trending assets. 1 request unit."""
    return _fit(_get("/overview"))


@mcp.tool()
def get_rating(sort: str = "discussion", limit: int = 25, offset: int = 0, sector: str | None = None) -> dict:
    """Assets ranked by discussion (default) or mcap, volume, chg_24h, rank. Returns price, indices, mentions."""
    return _fit(_get("/rating", {"sort": sort, "limit": limit, "offset": offset, "sector": sector}))


@mcp.tool()
def get_asset(asset_id: str) -> dict:
    """Asset card: price, discussion and social indices, mentions, sentiment. asset_id as in get_rating, e.g. 'bitcoin'."""
    return _fit(_get("/assets/" + quote(asset_id, safe="")))


@mcp.tool()
def get_usage() -> dict:
    """Your plan, remaining quota and usage of this key. Not counted against the quota."""
    return _get("/usage")


@mcp.tool()
def pulse_catalog(group: str | None = None) -> dict:
    """List all endpoints of the keyed API (about 95): id, group, tier, cost, parameters, description. Public, needs no key."""
    cat = _get("/catalog", auth=False)
    out = []
    for e in cat:
        if group and e.get("group") != group:
            continue
        out.append({
            "id": e["id"], "group": e.get("group"), "tier": e.get("tier"), "cost": e.get("cost"),
            "params": e.get("params", []),
            "description": e.get("en"),
        })
    return {"count": len(out), "endpoints": out}


@mcp.tool()
def pulse_call(endpoint_id: str, params: dict | None = None) -> dict:
    """Run any endpoint from pulse_catalog by its id, e.g. endpoint_id='get_l1_networks', params={'hours': 24}.
    Path parameters (such as asset_id) go into params too. Paid endpoints need a plan that includes them."""
    params = dict(params or {})
    entry = next((e for e in _get("/catalog", auth=False) if e["id"] == endpoint_id), None)
    if not entry:
        raise ValueError("unknown endpoint_id; call pulse_catalog first")
    path = entry["path"]
    for name in re.findall(r"\{(\w+)\}", path):
        if name not in params:
            raise ValueError("missing path parameter: " + name)
        path = path.replace("{%s}" % name, quote(str(params.pop(name)), safe=""))
    return _fit(_get(path, params, method=entry.get("method", "GET")))


def main() -> None:
    if "--version" in sys.argv:
        from . import __version__
        print(__version__)
        return
    mcp.run()


if __name__ == "__main__":
    main()
