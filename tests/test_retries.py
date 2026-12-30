import httpx
import pytest

from pulse_mcp.client import PulseError


def scripted(*answers):
    """A handler that returns (or raises) the given answers one by one."""
    queue = list(answers)

    def handler(request):
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return handler


def test_gateway_errors_are_retried(api):
    pauses = []
    client = api(scripted(httpx.Response(502), httpx.Response(503), httpx.Response(200, json={"a": 1})),
                 sleep=pauses.append)
    assert client.request("/overview") == {"a": 1}
    assert pauses == [1, 2]


def test_network_errors_are_retried_then_raised(api):
    pauses = []
    failures = [httpx.ConnectError("down")] * 3
    client = api(scripted(*failures), sleep=pauses.append)
    with pytest.raises(httpx.ConnectError):
        client.request("/overview")
    assert pauses == [1, 2]


def test_client_errors_are_not_retried(api):
    client = api(scripted(httpx.Response(404, json={"detail": "Not Found"})), sleep=pytest.fail)
    with pytest.raises(PulseError):
        client.request("/nope")


def test_post_is_never_retried(api):
    client = api(scripted(httpx.Response(503)), sleep=pytest.fail)
    with pytest.raises(PulseError):
        client.request("/trader/watch", method="POST")


def test_rate_limit_waits_as_long_as_the_server_asks(api):
    pauses = []
    client = api(scripted(httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200, json=[])),
                 sleep=pauses.append)
    assert client.request("/overview") == []
    assert pauses == [7]


def test_long_rate_limit_is_reported_at_once(api):
    client = api(scripted(httpx.Response(429, headers={"Retry-After": "3600"})), sleep=pytest.fail)
    with pytest.raises(PulseError) as caught:
        client.request("/overview")
    assert caught.value.status == 429
