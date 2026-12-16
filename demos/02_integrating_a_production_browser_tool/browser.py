"""Native Browserbase `browse` CLI wrapper: remote cloud session, built-in cursor overlay, and clean stop."""

import atexit
import json
import subprocess
import sys
from pathlib import Path

from output import tagged

DEMO_DIR = Path(__file__).parent
BROWSE = DEMO_DIR / "node_modules/.bin/browse"
SESSION = "demo2"

_replay_url = None


def browse(*args, quiet=False):
    command = [str(BROWSE), *args, "--session", SESSION]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=60)
        raw = proc.stdout.strip() or proc.stderr.strip()
        try:
            reply = json.loads(raw) if raw else {}
        except ValueError:
            reply = {"raw": raw}
        if proc.returncode != 0:
            reply = {"error": reply.get("error") or raw or f"browse exited {proc.returncode}"}
    except subprocess.TimeoutExpired:
        reply = {"error": f"browse timed out after 60s: {' '.join(args)}"}
    if not quiet:
        print(tagged("browser", f"{' '.join(args)[:60]} -> {json.dumps(reply)[:95]}"))
    return reply


def _cleanup():
    browse("stop")
    if _replay_url:
        print("\n" + tagged("cloud", f"Session Replay: {_replay_url}"))


def open_session(start_url="about:blank", remote=True):
    global _replay_url
    if not BROWSE.exists():
        sys.exit("[error] browse CLI is missing. Run `npm install` in this directory.")
    atexit.register(_cleanup)

    # Clear any stale daemon left behind by an interrupted run
    browse("stop", "--force", quiet=True)

    mode_flags = ["--remote"] if remote else ["--local", "--headed"]
    info = browse("open", start_url, *mode_flags)
    if "error" in info:
        sys.exit(f"[error] Could not start browse session: {info['error']}")

    # Enable Browserbase's native visible cursor overlay
    browse("cursor")

    if remote:
        debug_url = info.get("browserbaseDebugUrl", "")
        live_view_url = debug_url.replace("/devtools/inspector.html", "/devtools-fullscreen/inspector.html")
        _replay_url = info.get("browserbaseSessionUrl")
        print(tagged("cloud", f"Browserbase session: {info.get('browserbaseSessionId')}"))
        print(tagged("cloud", f"Live View URL: {live_view_url}"))
        print(tagged("cloud", f"Replay URL (available after close): {_replay_url}"))
    else:
        print(tagged("cloud", f"Local Chrome session '{SESSION}' started on {start_url}"))
    return info
