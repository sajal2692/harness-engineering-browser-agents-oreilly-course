# Harness Engineering for Browser Agents

Companion repository for the O'Reilly live course **Harness Engineering for Browser
Agents**, taught by Sajal Sharma.

You can follow both instructor-led demos in class without installing anything. This
repository lets you read the code during the session and run the demos yourself afterwards.

## Repository map

```text
demos/01_building_browser_tools/                  Demo 1: snapshot, click, and type built from Chrome DevTools Protocol commands (IKEA Canada)
demos/02_integrating_a_production_browser_tool/   Demo 2: Browserbase `browse` CLI, Live View, automatic Human Handoffs, and Session Replay (saucedemo.com)
demos/03_agent_browser_reference/                 Bonus: Vercel Labs `agent-browser` on IKEA Canada with domain limits, action policy, nonce boundaries, and snapshot diffs
tests/                                            Checks that call Demo 1 / reference tools on IKEA, with no model
pyproject.toml                                    Pinned Python dependencies
.env.example                                      Template for Anthropic and Browserbase API keys
```

Each demo directory has its own README with setup, how to run it, and troubleshooting.

## The demos

| | Demo 1: Building Browser Tools | Demo 2: Cloud Browser & Human Handoff | Bonus: `agent-browser` Reference |
|---|---|---|---|
| Focus | Browser primitives from raw CDP | Native cloud browser CLI, Live View, automatic handoffs, and Session Replay | CLI-level domain limits, action policy, nonce boundaries, and snapshot diffs |
| Tool | Raw CDP over WebSocket | Browserbase `browse` CLI (`browse.sh`) | Vercel Labs `agent-browser` |
| Start here | [demos/01_building_browser_tools](demos/01_building_browser_tools/README.md) | [demos/02_integrating_a_production_browser_tool](demos/02_integrating_a_production_browser_tool/README.md) | [demos/03_agent_browser_reference](demos/03_agent_browser_reference/README.md) |

## Requirements

- macOS, Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/)
- Node.js 22 or newer
- An Anthropic API key (`ANTHROPIC_API_KEY`). All demos use Claude Sonnet 5.5
- A Browserbase API key (`BROWSERBASE_API_KEY`) for Demo 2 cloud mode (or pass `--local` to run locally)

## Setup

From this directory:

```bash
uv sync
npx @puppeteer/browsers@3.2.3 install chrome@154.0.8037.57 --path .browsers
cp .env.example .env
```

The second command downloads Chrome for Testing into `.browsers/` (about 370 MB) for Demo 1 and the `agent-browser` reference demo. Add your `ANTHROPIC_API_KEY` (and `BROWSERBASE_API_KEY` for Demo 2 cloud mode) to `.env`.
