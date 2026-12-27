"""Shared fixtures: route the server through an in-memory HTTP transport."""
import httpx
import pytest

from pulse_mcp import server
from pulse_mcp.client import PulseClient


@pytest.fixture
def api(monkeypatch):
    """Call api(handler) to answer every request of the server with `handler`."""

    def install(handler, key: str = "test-key", **options):
        client = PulseClient(key=key, base="https://api.example.test/pro/v1",
                             transport=httpx.MockTransport(handler), **options)
        monkeypatch.setattr(server, "_client", client)
        return client

    return install
