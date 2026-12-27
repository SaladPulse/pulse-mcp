"""Unit tests for the server helpers. No network and no API key needed."""
import httpx
import pytest

from pulse_mcp import server


def test_missing_key_points_to_the_connect_page(monkeypatch):
    monkeypatch.delenv("PULSE_API_KEY", raising=False)
    with pytest.raises(ValueError, match="PULSE_API_KEY"):
        server._key()


def test_fit_wraps_lists():
    assert server._fit([1, 2]) == {"items": [1, 2]}


def test_fit_cuts_long_lists_and_says_so():
    res = server._fit({"rows": [{"name": "x" * 50}] * 500}, limit=2000)
    assert len(res["rows"]) < 500
    assert "_truncated" in res


def test_api_error_message_is_surfaced(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(403, json={"error": {"code": "plan_required", "message": "paid plan"}})

    monkeypatch.setattr(server.httpx, "get", fake_get)
    with pytest.raises(ValueError, match=r"paid plan \(HTTP 403\)"):
        server._get("/heatmap", auth=False)


def test_pulse_call_sends_post_endpoints_as_post(monkeypatch):
    catalog = [{"id": "watch_token", "method": "POST", "path": "/trader/watch"}]
    sent = {}

    def fake_get(url, **kwargs):
        assert url.endswith("/catalog"), "POST endpoint must not be requested with GET"
        return httpx.Response(200, json=catalog)

    def fake_post(url, **kwargs):
        sent.update(url=url, body=kwargs["json"])
        return httpx.Response(200, json={"ok": True})

    monkeypatch.setenv("PULSE_API_KEY", "test-key")
    monkeypatch.setattr(server.httpx, "get", fake_get)
    monkeypatch.setattr(server.httpx, "post", fake_post)
    assert server.pulse_call("watch_token", {"token": "bitcoin"}) == {"ok": True}
    assert sent["url"].endswith("/trader/watch")
    assert sent["body"] == {"token": "bitcoin"}
