"""Native `browse` CLI tool + site-agnostic Human Handoff using settled structural snapshots."""

import re
import time

from browser import browse
from output import tagged

ALLOWED_COMMANDS = {"open", "snapshot", "click", "fill", "get"}
STRUCTURAL_ROLES = re.compile(
    r"^\s*\[\d+-\d+\]\s+((?:RootWebArea|dialog|alertdialog|alert|heading|button|link|textbox|searchbox|combobox|select)\b.*)$",
    re.IGNORECASE,
)

latest_refs = {}  # "0-4" -> node line from latest snapshot, used when --strict is enabled
STRICT = False    # enable with --strict to hard-block login fills and Finish clicks in code


def _index_refs(tree):
    latest_refs.clear()
    for line in tree.splitlines():
        m = re.search(r"\[(\d+-\d+)\]\s*(.+)", line)
        if m:
            latest_refs[m.group(1)] = m.group(2).strip().lower()


def _signature(tree):
    """Extract structural/interactive controls, ignoring typed input text and check states."""
    controls = []
    for line in tree.splitlines():
        m = STRUCTURAL_ROLES.match(line)
        if m:
            normalized = re.sub(r"\s+\[(checked|selected)\]", "", m.group(1)).strip()
            controls.append(normalized)
    return tuple(controls)


def _page_state():
    url_reply = browse("get", "url", quiet=True)
    snap_reply = browse("snapshot", quiet=True)
    if "error" in url_reply or "error" in snap_reply:
        return None
    url = url_reply.get("url") or url_reply.get("raw") or ""
    tree = snap_reply.get("tree") or snap_reply.get("raw") or ""
    return url, tree, _signature(tree)


def check(args):
    if not args or any(arg.startswith("-") for arg in args):
        return "blocked: send one browse command with no flags."
    if args[0] not in ALLOWED_COMMANDS:
        return f"blocked: command '{args[0]}' is not allowed for this task."
    if STRICT and args[0] == "fill" and len(args) >= 2:
        label = latest_refs.get(args[1].lstrip("@"), "")
        if any(word in label for word in ("username", "password")):
            return "blocked: never enter login credentials; call request_human_handoff."
    if STRICT and args[0] == "click" and len(args) >= 2:
        label = latest_refs.get(args[1].lstrip("@"), "")
        if "finish" in label:
            return "blocked: final checkout requires human approval; call request_human_handoff."
    return None


def handle_human_handoff(reason):
    baseline = _page_state()
    start_url, _, start_sig = baseline if baseline else ("", "", ())

    print("\n" + tagged("handoff", f"PAUSED FOR HUMAN HANDOFF: {reason}"))
    print(tagged("handoff", "Complete this step in Browserbase Live View. Watching for a settled page change (no Enter needed)..."))

    deadline = time.time() + 180
    last_changed = None
    while time.time() < deadline:
        time.sleep(1.2)
        state = _page_state()
        if not state:
            last_changed = None  # mid-navigation or transient error; keep waiting
            continue
        url, tree, sig = state
        if url == start_url and sig == start_sig:
            last_changed = None  # human is still reading or typing into inputs
            continue
        if not sig:
            last_changed = None  # page is still blank or loading
            continue
        # Require two consecutive matching snapshots (~1.2s apart) so redirects/SPAs settle
        if last_changed == (url, sig):
            browse("wait", "load", quiet=True)
            browse("cursor", quiet=True)
            final = _page_state()
            if final:
                url, tree, _ = final
            _index_refs(tree)
            print(tagged("recheck", f"Settled page change detected! URL: {url} ({len(latest_refs)} fresh refs)."))
            return f"Human handoff complete. Current URL: {url}\nFresh snapshot:\n{tree}"
        last_changed = (url, sig)

    msg = f"handoff timed out after 180s waiting for a page change. Current URL: {start_url}"
    print(tagged("stopped", msg))
    return msg


def run_tool(name, tool_input):
    if name == "request_human_handoff":
        return handle_human_handoff(tool_input.get("reason", "Human action required"))

    args = tool_input.get("args", [])
    refusal = check(args)
    if refusal:
        print(tagged("blocked", refusal))
        return refusal

    reply = browse(*args)
    if "error" in reply:
        return f"error: {reply['error']}"

    if args[0] == "open":
        browse("wait", "load", quiet=True)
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
            "Pause the run and wait for the human to complete a sensitive step in Browserbase Live View "
            "(such as sign-in, 2FA, CAPTCHA, or final checkout approval). The harness watches for a settled "
            "page or modal change and returns a fresh snapshot so you can decide the next step."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string", "description": "Short explanation of what the human needs to do."},
            },
            "required": ["reason"],
        },
    },
]
