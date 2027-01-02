import httpx
import pytest

from pulse_mcp import server

CATALOG = [
    {"id": "get_overview", "path": "/overview", "group": "market", "tier": "free", "cost": 1,
     "en": "Market overview"},
    {"id": "get_heatmap", "path": "/heatmap", "group": "market", "tier": "paid", "cost": 1,
     "en": "Heatmap of discussion"},
    {"id": "get_memes", "path": "/memes", "group": "memes", "tier": "paid", "cost": 1, "en": "Meme tokens"},
]


@pytest.mark.parametrize("filters, ids", [
    ({}, ["get_overview", "get_heatmap", "get_memes"]),
    ({"group": "market"}, ["get_overview", "get_heatmap"]),
    ({"tier": "free"}, ["get_overview"]),
    ({"search": "HEATMAP"}, ["get_heatmap"]),
    ({"group": "market", "tier": "paid", "search": "discussion"}, ["get_heatmap"]),
])
def test_filters(api, filters, ids):
    api(lambda request: httpx.Response(200, json=CATALOG))
    result = server.pulse_catalog(**filters)
    assert [e["id"] for e in result["endpoints"]] == ids
    assert result["count"] == len(ids)
