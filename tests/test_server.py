"""Unit tests for the MCP tools. No network and no API key needed."""
import json

import httpx
import pytest

from pulse_mcp import server


def test_missing_key_points_to_the_connect_page(api):
    api(lambda request: httpx.Response(200, json={}), key="")
    with pytest.raises(ValueError, match="PULSE_API_KEY"):
        server.get_overview()


def test_fit_wraps_lists():
    assert server._fit([1, 2]) == {"items": [1, 2]}


def test_fit_cuts_long_lists_and_says_so():
    res = server._fit({"rows": [{"name": "x" * 50}] * 500}, limit=2000)
    assert len(res["rows"]) < 500
    assert "_truncated" in res


def test_api_error_message_is_surfaced(api):
    api(lambda request: httpx.Response(403, json={"error": {"code": "plan_required", "message": "paid plan"}}))
    with pytest.raises(ValueError, match="paid plan"):
        server.get_overview()


def test_pulse_call_sends_post_endpoints_as_post(api):
    seen = []

    def handler(request):
        seen.append(request)
        if request.url.path.endswith("/catalog"):
            return httpx.Response(200, json=[{"id": "watch_token", "method": "POST", "path": "/trader/watch"}])
        return httpx.Response(200, json={"ok": True})

    api(handler)
    assert server.pulse_call("watch_token", {"token": "bitcoin"}) == {"ok": True}
    assert seen[-1].method == "POST"
    assert json.loads(seen[-1].content) == {"token": "bitcoin"}
