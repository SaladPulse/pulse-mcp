import httpx
import pytest

from pulse_mcp.client import PulseError
from pulse_mcp.server import client


@pytest.mark.parametrize("status, body, code, text", [
    (403, {"error": {"code": "plan_required", "message": "paid plan"}}, "plan_required", "paid plan"),
    (404, {"detail": "Not Found"}, "", "Not Found"),
    (502, "<html>bad gateway</html>", "", "API error"),
    (422, {"detail": [{"loc": ["query", "limit"]}]}, "", "API error"),
])
def test_error_shapes(status, body, code, text):
    kwargs = {"text": body} if isinstance(body, str) else {"json": body}
    error = PulseError.from_response(httpx.Response(status, **kwargs))
    assert (error.status, error.code) == (status, code)
    assert text in str(error)


def test_request_raises_pulse_error(api):
    api(lambda request: httpx.Response(401, json={"error": {"code": "bad_key", "message": "Invalid key"}}))
    with pytest.raises(PulseError) as caught:
        client().request("/overview")
    assert caught.value.code == "bad_key"


@pytest.mark.parametrize("code", ["no_key", "bad_key", "plan_required", "not_found"])
def test_known_codes_come_with_a_next_step(code):
    error = PulseError("message", 400, code)
    assert len(str(error)) > len("message (HTTP 400, %s)" % code)


def test_unknown_code_has_no_hint():
    assert str(PulseError("message", 400, "other")) == "message (HTTP 400, other)"
