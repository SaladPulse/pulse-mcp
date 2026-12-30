import pytest

from pulse_mcp.client import PulseClient


def test_defaults(monkeypatch):
    monkeypatch.delenv("PULSE_TIMEOUT", raising=False)
    monkeypatch.delenv("PULSE_MAX_RETRIES", raising=False)
    client = PulseClient(key="k")
    assert (client.timeout, client.max_retries) == (45, 2)


def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("PULSE_TIMEOUT", "10")
    monkeypatch.setenv("PULSE_MAX_RETRIES", "0")
    client = PulseClient(key="k")
    assert (client.timeout, client.max_retries) == (10, 0)


@pytest.mark.parametrize("name, value", [("PULSE_TIMEOUT", "soon"), ("PULSE_TIMEOUT", "0"),
                                         ("PULSE_MAX_RETRIES", "50")])
def test_bad_values_are_rejected(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match=name):
        PulseClient(key="k")
