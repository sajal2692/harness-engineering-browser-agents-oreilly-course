---
name: browse-cli-handoff
description: How to drive Browserbase's native `browse` CLI and request human handoff for login and final checkout.
---

# Browserbase `browse` CLI + Human Handoff

Call the `browser` tool with one `browse` command as a list of strings (no CLI flags).

## Commands

| Command | What it does |
|---|---|
| `["snapshot"]` | Return the accessibility tree with refs like `[0-4]` (includes text and prices) |
| `["click", "@0-4"]` | Click an element by its snapshot ref (prefix with `@`) |
| `["fill", "@0-8", "text"]` | Fill an input field by its snapshot ref |
| `["open", "<url>"]` | Open an allowed URL |
| `["get", "url"]` | Read the current page URL |

## Refs

- `snapshot` prints nodes like `[0-4] button: Add to cart`. Pass the ref prefixed with `@`, e.g. `["click", "@0-4"]`.
- After navigation or page changes, take a fresh `["snapshot"]` before clicking again.

## Human Handoff

- **Login (`kind: "login"`):** Never enter usernames or passwords yourself. When you see a login page, call `request_human_handoff` with `kind: "login"`.
- **Final Checkout (`kind: "checkout"`):** You may click Checkout, fill in the shipping details, and click Continue to reach the Checkout Overview page, but NEVER click Finish yourself. On the Checkout Overview page, call `request_human_handoff` with `kind: "checkout"` so the human can review the total and click Finish.
- The harness automatically detects when the human finishes in the browser and returns a fresh snapshot.
