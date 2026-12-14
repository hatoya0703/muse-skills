#!/usr/bin/env python3
"""Sampling plan for the muse-insights deep analysis. Standard library only.

Input: a JSON list of chats, [{"chat": "<id>", "last": "<ISO 8601 time>", "user_turns": <int>}, ...],
built by the agent from the chat listing tool (all "last" values in one timezone and format).
Output: which chats to read and how many user+assistant turn pairs from each, within a
character budget. Message bodies never pass through this script. It reads files only;
the only file written is --out.
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

TOTAL_CHARS = 40_000   # budget for message text read in one deep analysis (characters, not tokens)
MAX_CHATS = 10
MIN_USER_TURNS = 2     # chats with fewer user turns are not analysed
USER_CAP = 400         # characters kept per user message (head)
ASSIST_CAP = 200       # characters kept per assistant reply (head)
MIN_PAIRS = 3          # fewer pairs per chat than this is not worth reading
PAIR = USER_CAP + ASSIST_CAP


def load_json(path):
    """Return (data, problem). problem is None, 'not found' or 'unreadable: <reason>'."""
    try:
        return json.loads(Path(path).expanduser().read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, "not found"
    except (OSError, ValueError) as e:
        return None, f"unreadable: {type(e).__name__}"


def valid(c):
    return (isinstance(c, dict) and isinstance(c.get("chat"), str) and c["chat"] != ""
            and isinstance(c.get("last"), str) and c["last"] != ""
            and isinstance(c.get("user_turns"), int) and not isinstance(c["user_turns"], bool)
            and c["user_turns"] >= 0)


def plan(chats, state, budget=TOTAL_CHARS, max_chats=MAX_CHATS):
    warns = []
    ok = [c for c in chats if valid(c)]
    if len(ok) != len(chats):
        warns.append(f"{len(chats) - len(ok)} malformed entry(ies) ignored")
    live = [c for c in ok if c["user_turns"] >= MIN_USER_TURNS]

    def seen(c):
        s = state.get(c["chat"])
        return isinstance(s, str) and c["last"] <= s

    todo = [c for c in live if not seen(c)]
    todo.sort(key=lambda c: c["chat"])                     # last tie-break: id ascending
    todo.sort(key=lambda c: c["last"], reverse=True)       # then newer first
    todo.sort(key=lambda c: -c["user_turns"])              # primary: more user turns first
    n = min(max_chats, len(todo), budget // (MIN_PAIRS * PAIR))
    if todo and n == 0:
        warns.append(f"budget {budget} is too small for {MIN_PAIRS} pairs of even one chat; deep analysis skipped")
    pairs = (budget // n) // PAIR if n else 0
    sel = [dict(c, pairs=min(pairs, c["user_turns"])) for c in todo[:n]]
    return {"warns": warns, "candidates": len(chats), "short": len(ok) - len(live),
            "unchanged": len(live) - len(todo), "beyond_cap": len(todo) - n, "selected": sel,
            "budget": budget, "max_chats": max_chats,
            "new_state": {**state, **{c["chat"]: c["last"] for c in sel}}}


def render(r, state):
    out = ["# Deep-analysis plan", "", "## Warnings", ""]
    out += [f"- WARN: {w}" for w in r["warns"]] or ["- none"]
    out += ["", f"- budget: {r['budget']} chars of message text, at most {r['max_chats']} chats, "
                f"{USER_CAP}/{ASSIST_CAP} chars kept per user message / assistant reply",
            f"- chats listed: {r['candidates']}; unchanged since last analysis: {r['unchanged']}; "
            f"fewer than {MIN_USER_TURNS} user turns: {r['short']}; beyond the cap: {r['beyond_cap']}",
            "", "| rank | chat | user turns | pairs to read | analysed up to |", "|---|---|---|---|---|"]
    for i, c in enumerate(r["selected"], 1):
        out.append(f"| {i} | {c['chat']} | {c['user_turns']} | {c['pairs']} | {state.get(c['chat'], '-')} |")
    out += ["", "Save this line to deep-state.json only after the report is written; "
                "delete the chats you did not actually read from it first:", "",
            "state-json: " + json.dumps(r["new_state"], ensure_ascii=False, sort_keys=True)]
    return "\n".join(out) + "\n"


def selftest():
    chats = [
        {"chat": "a", "last": "2026-12-13T10:00", "user_turns": 30},
        {"chat": "b", "last": "2026-12-12T10:00", "user_turns": 30},
        {"chat": "c", "last": "2026-12-10T10:00", "user_turns": 50},
        {"chat": "d", "last": "2026-12-13T09:00", "user_turns": 1},
        {"chat": "e", "last": "2026-12-09T10:00", "user_turns": 20},
        {"chat": "g", "last": "2026-12-13T00:00", "user_turns": 4},
        {"chat": "f", "user_turns": 5},
    ]
    state = {"e": "2026-12-09T10:00", "g": "2026-12-11"}
    r = plan(chats, state)
    text = render(r, state)
    want = ["| 1 | c | 50 | 16 | - |", "| 2 | a | 30 | 16 | - |", "| 3 | b | 30 | 16 | - |",
            "| 4 | g | 4 | 4 | 2026-12-11 |", "1 malformed", "unchanged since last analysis: 1",
            "fewer than 2 user turns: 1", '"e": "2026-12-09T10:00"', '"a": "2026-12-13T10:00"']
    missing = [w for w in want if w not in text]
    if render(plan(chats[::-1], state), state) != text:
        missing.append("order-dependent")
    if state != {"e": "2026-12-09T10:00", "g": "2026-12-11"}:
        missing.append("state-mutated")
    r2 = plan(chats, state, max_chats=2)
    if len(r2["selected"]) != 2 or r2["beyond_cap"] != 2:
        missing.append("cap")
    r3 = plan(chats, state, budget=1000)
    if r3["selected"] or not any("skipped" in w for w in r3["warns"]):
        missing.append("small-budget")
    if plan([], {})["warns"]:
        missing.append("empty-warn")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "bad.json").write_text("{bad", encoding="utf-8")
        if not (load_json(Path(tmp) / "bad.json")[1] or "").startswith("unreadable"):
            missing.append("bad-json")
        if load_json(Path(tmp) / "none.json")[1] != "not found":
            missing.append("not-found")
    if missing:
        print("selftest FAILED:", missing, file=sys.stderr)
        return 1
    print("selftest OK")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chats", help="JSON list of chats (see module docstring)")
    ap.add_argument("--state", help="deep-state.json: {chat: last analysed time}; a missing file means all chats are new")
    ap.add_argument("--budget-chars", type=int, default=TOTAL_CHARS)
    ap.add_argument("--max-chats", type=int, default=MAX_CHATS)
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.chats:
        ap.error("--chats is required")
    chats, prob = load_json(a.chats)
    if prob or not isinstance(chats, list):
        print(f"chat list {prob or 'is not a JSON list'}", file=sys.stderr)
        return 2
    state, warns = {}, []
    if a.state:
        s, prob = load_json(a.state)
        if prob == "not found":
            pass
        elif prob or not isinstance(s, dict):
            warns.append(f"state file {prob or 'is not a JSON object'}; every chat is treated as new")
        else:
            state = s
    r = plan(chats, state, max(a.budget_chars, 0), max(a.max_chats, 1))
    r["warns"] = warns + r["warns"]
    text = render(r, state)
    if a.out:
        Path(a.out).expanduser().parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).expanduser().write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
