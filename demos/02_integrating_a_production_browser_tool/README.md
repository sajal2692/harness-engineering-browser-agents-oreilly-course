# Demo 2: Integrating a Production Browser Tool (Browserbase `browse` CLI + Human Handoff)

Uses the exact same Claude agent loop (`agent.py`) from Demo 1, backed by Browserbase's native `browse` CLI (`browse.sh`) with:

- **Cloud browser sessions & Live View** (`browse open --remote`)
- **Native visible cursor overlay** (`browse cursor`)
- **Skill-guided Human Handoffs** (`skill/SKILL.md` + `request_human_handoff`) for login and final checkout approval
- **Site-agnostic browser-signal resumption** (watches for a settled structural snapshot or URL change while ignoring input typing, then returns a fresh snapshot so Claude decides the next step with zero Enter key needed)
- **Session Replay** printed on exit

## Setup

From this directory:

```bash
npm install
```

Add `BROWSERBASE_API_KEY` (and `ANTHROPIC_API_KEY`) to `../../.env`.

## Run

```bash
uv run main.py              # Browserbase cloud mode (prints Live View URL, waits for Enter to start)
uv run main.py --strict     # Also enable hardcoded login/Finish blocks in tools.py
uv run main.py --local      # Fallback to local headed Chrome (no Browserbase key needed)
uv run main.py --step       # Pause for Enter at each turn
```
