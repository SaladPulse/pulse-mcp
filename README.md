# pulse-mcp
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-saladpulse-pulse-mcp-b46d7d9b/badge.svg)](https://www.tensorblock.co/mcp/servers/github-saladpulse-pulse-mcp-b46d7d9b)


[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Release](https://img.shields.io/github/v/release/SaladPulse/pulse-mcp?include_prereleases)](https://github.com/SaladPulse/pulse-mcp/releases) [![Check](https://github.com/SaladPulse/pulse-mcp/actions/workflows/check.yml/badge.svg)](https://github.com/SaladPulse/pulse-mcp/actions/workflows/check.yml) [![Stars](https://img.shields.io/github/stars/SaladPulse/pulse-mcp?style=flat)](https://github.com/SaladPulse/pulse-mcp/stargazers) [![Last commit](https://img.shields.io/github/last-commit/SaladPulse/pulse-mcp)](https://github.com/SaladPulse/pulse-mcp/commits) ![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![MCP](https://img.shields.io/badge/MCP-server-ff3b2a)

An **MCP server for crypto market attention**: let Claude, Cursor or any MCP-capable agent answer "what is the market talking about right now?" with numbers instead of guesses. Data comes from the [SAL'AD PULSE](https://altpulse.pro) API: Social Index 0-100, Fear & Greed, per-asset discussion and sentiment, L1 ecosystems, narratives, segments, events, AI-market indices.

![Claude Code using pulse-mcp](docs/assets/mcp-session.png)

## Why

- Your agent gets **measured attention** (index 0-100, 24h change, mentions) instead of summarising headlines.
- Small and transparent: one Python file, every tool call is one HTTPS request with your key. Nothing is stored or logged.
- Reaches the whole keyed API (about 95 endpoints) through two generic tools, so new endpoints work without an update.

## Quickstart

1. Get a key: https://altpulse.pro/#/connect (keys start with `pk_live_`; the keyed API opens gradually, whitelist first). No key yet? The [open endpoints](https://github.com/SaladPulse/pulse-api) need none.
2. Add the server to your client.

**Claude Code**

```bash
claude mcp add pulse --env PULSE_API_KEY=pk_live_... -- uvx --from git+https://github.com/SaladPulse/pulse-mcp pulse-mcp
```

**Claude Desktop** / **Cursor**: see [`examples/claude_desktop_config.json`](examples/claude_desktop_config.json) and [`examples/cursor-mcp.json`](examples/cursor-mcp.json).

**pip**

```bash
pip install git+https://github.com/SaladPulse/pulse-mcp
PULSE_API_KEY=pk_live_... pulse-mcp          # stdio server
```

Then ask: *"What is the crypto market talking about right now? Use get_overview and get_rating."*

## Tools

| Tool | What it does |
|---|---|
| `get_overview` | Social Index, Fear & Greed, market cap, BTC dominance, trending assets |
| `get_rating` | assets ranked by discussion (or mcap, volume, 24h change) |
| `get_asset` | asset card: price, indices, mentions, sentiment |
| `get_usage` | your plan and remaining quota (free to call) |
| `pulse_catalog` | list every endpoint with parameters (public, no key needed) |
| `pulse_call` | run any endpoint by id, e.g. `get_l1_networks` with `{"hours": 24}` |

Free keys include overview, rating, asset cards, discussed, indices, narratives, segments, L1 networks, events and the AI-market block. Deeper layers (history, derivatives, people, on-chain) need a paid plan: see the plans page on the site.

## Use from Python

```bash
PULSE_API_KEY=pk_live_... python examples/agent.py
```

```text
BTC mentions 24h: 995.0 change 24h %: 1.02
SOL mentions 24h: 418.0 change 24h %: -0.13
ETH mentions 24h: 603.0 change 24h %: -1.22
```

More prompts: [`examples/prompts.md`](examples/prompts.md). Smoke test: `python tests/smoke.py`.

## Configuration

| Variable | Default | |
|---|---|---|
| `PULSE_API_KEY` | none (required) | your key |
| `PULSE_BASE` | `https://altpulse.pro/pro/v1` | API base URL |
| `PULSE_TIMEOUT` | `45` | seconds to wait for one request (1-300) |
| `PULSE_MAX_RETRIES` | `2` | repeats of a GET after a network error, 429 or 502-504 (0-5) |

## Contributing

Issues and small pull requests are welcome: [CONTRIBUTING.md](CONTRIBUTING.md). Questions go to Discussions.

## License

MIT. Data: please credit `SAL'AD PULSE, altpulse.pro`.

> Not financial advice. Data is informational.
