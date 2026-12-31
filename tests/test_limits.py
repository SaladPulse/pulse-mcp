import httpx


def test_quota_headers_are_remembered(api):
    headers = {"X-Plan": "free", "X-RateLimit-Limit-Minute": "30", "X-RateLimit-Remaining-Minute": "29",
               "X-Quota-Month": "10000", "X-Quota-Remaining": "9981"}
    client = api(lambda request: httpx.Response(200, json={}, headers=headers))
    client.request("/overview")
    assert client.limits == {"plan": "free", "per_minute": 30, "per_minute_remaining": 29,
                             "month": 10000, "month_remaining": 9981}


def test_answers_without_headers_keep_the_last_numbers(api):
    answers = [httpx.Response(200, json={}, headers={"X-Quota-Remaining": "5"}), httpx.Response(200, json={})]
    client = api(lambda request: answers.pop(0))
    client.request("/overview")
    client.request("/catalog", auth=False)
    assert client.limits == {"month_remaining": 5}
