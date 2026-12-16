"""Native `browse` CLI tool + automatic browser-signal Human Handoff (login & final checkout)."""

import re
import time

from browser import browse
from output import tagged

ALLOWED_COMMANDS = {"open", "snapshot", "click", "fill", "get"}
HANDOFF_SIGNALS = {
    "login": "/inventory.html",
    "checkout": "/checkout-complete.html",
}

latest_refs = {}  # "0-4" -> node line from latest snapshot, used when --strict is enabled
STRICT = False    # enable with --strict to hard-block login fills and Finish clicks in code


def _index_refs(tree):
    latest_refs.clear()
    for line in tree.splitlines():
        m = re.search(r"\[(\d+-\d+)\]\s*(.+)", line)
        if m:
            latest_refs[m.group(1)] = m.group(2).strip().lower()


def check(args):
    if not args or any(arg.startswith("-") for arg in args):
        return "blocked: send one browse command with no flags."
    if args[0] not in ALLOWED_COMMANDS:
        return f"blocked: command '{args[0]}' is not allowed for this task."
    if STRICT and args[0] == "fill" and len(args) >= 2:
        label = latest_refs.get(args[1].lstrip("@"), "")
        if any(word in label for word in ("username", "password")):
            return "blocked: never enter login credentials; call request_human_handoff with kind='login'."
    if STRICT and args[0] == "click" and len(args) >= 2:
        label = latest_refs.get(args[1].lstrip("@"), "")
        if "finish" in label:
            return "blocked: final checkout requires human approval; call request_human_handoff with kind='checkout'."
    return None


def handle_human_handoff(kind, reason):
    expected_path = HANDOFF_SIGNALS.get(kind)
    if not expected_path:
        return f"error: unknown handoff kind '{kind}'. Use 'login' or 'checkout'."

    print("\n" + tagged("handoff", f"PAUSED FOR HUMAN HANDOFF ({kind}): {reason}"))
    print(tagged("handoff", f"Complete this step in Browserbase Live View. Watching browser for '{expected_path}' (no Enter needed)..."))

    deadline = time.time() + 180
    current_url = ""
    while time.time() < deadline:
        time.sleep(1.5)
        url_info = browse("get", "url", quiet=True)
        current_url = url_info.get("url") or url_info.get("raw") or ""
        if expected_path in current_url:
            break
    else:
        msg = f"handoff timed out after 180s waiting for {expected_path}. Current URL: {current_url}"
        print(tagged("stopped", msg))
        return msg

    # Recheck stage (Slide 45 & Pulse Check 54): re-enable cursor and take a fresh snapshot
    browse("cursor", quiet=True)
    snap = browse("snapshot")
    tree = snap.get("tree") or snap.get("raw") or str(snap)
    _index_refs(tree)
    print(tagged("recheck", f"Browser signal received! URL moved to {current_url} ({len(latest_refs)} fresh refs)."))
    return f"Human handoff ({kind}) complete. Current URL: {current_url}\nFresh snapshot:\n{tree}"


def run_tool(name, tool_input):
    if name == "request_human_handoff":
        return handle_human_handoff(
            tool_input.get("kind", "login"),
            tool_input.get("reason", "Human action required"),
        )

    args = tool_input.get("args", [])
    refusal = check(args)
    if refusal:
        print(tagged("blocked", refusal))
        return refusal

    reply = browse(*args)
    if "error" in reply:
        return f"error: {reply['error']}"

    if args[0] == "open":
        browse("cursor", quiet=True)
        return f"opened {args[1]}. Current URL: {reply.get('url', args[1])}. Take a snapshot to inspect the page."
    if args[0] == "snapshot":
        tree = reply.get("tree") or reply.get("raw") or str(reply)
        _index_refs(tree)
        return tree
    if args[0] in ("click", "fill"):
        time.sleep(0.4)  # brief pause so audience can follow cursor movement in Live View
        url_after = browse("get", "url", quiet=True).get("url", "unknown")
        return f"{args[0]} {args[1]}: done. Current URL: {url_after}. Take a fresh snapshot if the page changed."
    return str(reply.get("raw") or reply)


TOOLS = [
    {
        "name": "browser",
        "description": (
            'Run one native `browse` CLI command, for example ["snapshot"], ["click", "@0-4"], '
            '["fill", "@0-8", "Jane"], ["open", "https://www.saucedemo.com/"], or ["get", "url"].'
        ),
        "input_schema": {
            "type": "object",
            "properties": {"args": {"type": "array", "items": {"type": "string"}}},
            "required": ["args"],
        },
    },
    {
        "name": "request_human_handoff",
        "description": (
            "Pause the run and wait for the human to complete an action in Browserbase Live View. "
            "The harness automatically detects when the browser transitions to the next page, rechecks the session, "
            "and returns a fresh snapshot. Use kind='login' on sign-in pages and kind='checkout' on the final checkout overview."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["login", "checkout"], "description": "Type of human handoff."},
                "reason": {"type": "string", "description": "Short explanation of what the human needs to do."},
            },
            "required": ["kind", "reason"],
        },
    },
]
