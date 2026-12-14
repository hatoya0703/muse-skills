#!/usr/bin/env python3
"""Quantitative metrics for the muse-insights skill. Standard library only.

Reads local files under --home and prints a Markdown report. Only file names
and numbers are emitted (plus short correction-category labels); file bodies
are never copied into the output.
"""
import argparse
import re
import sys
import tempfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

RESIDENT = ["MEMORY.md", "AGENTS.md", "SOUL.md", "IDENTITY.md", "USER.md", "TOOLS.md"]
RESIDENT_WARN_CHARS = 60_000
CORRECTION_WARN_COUNT = 5
SAME_KIND_THRESHOLD = 3
LOG_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
# "訂正：<kind>／<place>"; the literal header form "訂正：種類／置き場 ＝ <kind>／<place>" is also accepted.
TAG = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?訂正[：:]\s*(?:種類／置き場\s*[＝=]\s*)?([^／。「」\n]{1,40})／")


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def resident_section(home):
    out = ["## Resident files", "", "| file | chars |", "|---|---|"]
    total = 0
    for name in RESIDENT:
        text = read(home / name)
        if text is None:
            out.append(f"| {name} | not found |")
        else:
            total += len(text)
            out.append(f"| {name} | {len(text)} |")
    out.append(f"| **total** | **{total}** |")
    return out, total


def daily_section(home, days, today):
    start = today - timedelta(days=days - 1)
    files, lines, kinds = 0, 0, Counter()
    log_dir = home / "memory"
    if log_dir.is_dir():
        for p in sorted(log_dir.iterdir()):
            m = LOG_NAME.match(p.name)
            if not m:
                continue
            d = date.fromisoformat(m.group(1))
            if not start <= d <= today:
                continue
            text = read(p)
            if text is None:
                continue
            files += 1
            lines += len(text.splitlines())
            for line in text.splitlines():
                t = TAG.match(line)
                if t:
                    kinds[t.group(1).strip()[:30]] += 1
    out = ["## Daily logs", ""]
    if not log_dir.is_dir():
        out.append("- memory/: not found")
    out += [f"- window: {start} .. {today} ({days} days)",
            f"- log files in window: {files}",
            f"- total lines: {lines}",
            f"- correction tags: {sum(kinds.values())}"]
    for k, n in kinds.most_common():
        out.append(f"  - {k}: {n}")
    return out, kinds


def listing(home, title, pattern, label):
    names = sorted(str(p.relative_to(home)) for p in home.glob(pattern) if p.is_file())
    out = [f"## {title}", ""]
    out.append(f"- {label}: {len(names)}" if names else f"- {label}: 0 (not found)")
    return out, names


def build(home, days, today):
    home = Path(home).expanduser()
    out = [f"# Muse insights metrics ({today})", ""]
    res, total = resident_section(home)
    daily, kinds = daily_section(home, days, today)
    skills_out, skills = listing(home, "Skills", "workspace/custom-skills/*/SKILL.md", "skills")
    skills_out += [f"  - {Path(s).parent.name}" for s in skills]
    goals_out, _ = listing(home, "Goals", "workspace/goals/*/GOAL.md", "goals")
    crons = set(home.glob("workspace/goals/*/crons/**/*.md")) | set(home.glob("workspace/cron.d/*.md"))
    cron_out = ["## Cron definitions", "",
                f"- definitions: {len(crons)}" if crons else "- definitions: 0 (not found)"]
    for block in (res, [""], daily, [""], skills_out, [""], goals_out, [""], cron_out):
        out += block

    corrections = sum(kinds.values())
    warns = []
    if total > RESIDENT_WARN_CHARS:
        warns.append(f"WARN: resident files total {total} chars (> {RESIDENT_WARN_CHARS})")
    if corrections >= CORRECTION_WARN_COUNT:
        warns.append(f"WARN: {corrections} corrections in {days} days (>= {CORRECTION_WARN_COUNT})")
    out += ["", "## Friction signals", ""] + (["- " + w for w in warns] or ["- none over threshold"])

    sug = []
    if total > RESIDENT_WARN_CHARS:
        sug.append("Resident files are large: compress or move case-specific knowledge into skills.")
    for k, n in kinds.most_common():
        if n >= SAME_KIND_THRESHOLD:
            sug.append(f"Correction kind '{k}' appeared {n} times: turn it into a rule, check, or script.")
    out += ["", "## Rule-based suggestions", ""] + (["- " + s for s in sug] or ["- none"])
    return "\n".join(out) + "\n"


def selftest():
    today = date.today()
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        (home / "AGENTS.md").write_text("a" * 61_000, encoding="utf-8")
        (home / "memory").mkdir()
        tag = "- 訂正：種類／置き場 ＝ 確認漏れ／運用\n"
        (home / "memory" / f"{today}.md").write_text(tag * 3 + "- 訂正：事実誤認／メモ\nplain\n", encoding="utf-8")
        (home / "memory" / f"{today - timedelta(days=30)}.md").write_text(tag, encoding="utf-8")
        (home / "workspace/custom-skills/demo").mkdir(parents=True)
        (home / "workspace/custom-skills/demo/SKILL.md").write_text("# demo\n", encoding="utf-8")
        (home / "workspace/goals/g1/crons").mkdir(parents=True)
        (home / "workspace/goals/g1/GOAL.md").write_text("# g\n", encoding="utf-8")
        (home / "workspace/goals/g1/crons/job.md").write_text("# j\n", encoding="utf-8")
        rep = build(home, 7, today)
        checks = ["| AGENTS.md | 61000 |", "| MEMORY.md | not found |", "log files in window: 1",
                  "correction tags: 4", "確認漏れ: 3", "WARN: resident files total 61000",
                  "skills: 1", "goals: 1", "definitions: 1", "Correction kind '確認漏れ' appeared 3 times"]
        missing = [c for c in checks if c not in rep]
        empty = build(Path(tmp) / "nope", 7, today)
        if "not found" not in empty:
            missing.append("empty-home not found")
    if missing:
        print("selftest FAILED:", missing, file=sys.stderr)
        return 1
    print("selftest OK")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out")
    ap.add_argument("--home", default="~")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    rep = build(a.home, max(a.days, 1), date.today())
    if a.out:
        Path(a.out).expanduser().parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).expanduser().write_text(rep, encoding="utf-8")
    else:
        sys.stdout.write(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
