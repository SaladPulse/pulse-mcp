import httpx


def test_catalog_is_downloaded_once_until_it_expires(api):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[{"id": "get_overview", "path": "/overview"}])

    client = api(handler)
    now = [1000.0]
    client._clock = lambda: now[0]
    client.catalog()
    client.catalog()
    assert len(calls) == 1
    now[0] += client.catalog_ttl + 1
    client.catalog()
    assert len(calls) == 2
