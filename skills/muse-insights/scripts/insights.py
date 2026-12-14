#!/usr/bin/env python3
"""Quantitative metrics for the muse-insights skill. Standard library only.

Reads local files under --home and prints a Markdown report. The output holds
file names, numbers and correction-class names from a fixed list. Free-text tag
labels and file bodies are never copied. The only file written is --out.
"""
import argparse
import re
import sys
import tempfile
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

RESIDENT = ["MEMORY.md", "AGENTS.md", "SOUL.md", "IDENTITY.md", "USER.md", "TOOLS.md"]
MAX_BYTES = 5_000_000      # larger files are reported as unreadable, not read
RESIDENT_GROWTH_PCT = 5    # WARN when the resident total grows this much vs --prev (initial value; tune)
DAY_SPIKE_RATIO = 1.5      # WARN when the last full day exceeds this multiple of the other days' mean
DAY_SPIKE_MIN = 5          # ...and has at least this many corrections
BASELINE_MIN_DAYS = 3      # other days needed before the spike check runs
CLASS_REPEAT = 3           # a class with this many corrections in the window is listed as a candidate
OTHER = "その他"
# First match wins; keywords are substrings of the tag's kind label. Tune against real logs.
CLASSES = [
    ("根拠", ("根拠",)),
    ("事実", ("事実", "データ誤り", "名称", "符号", "転記", "参考価格")),
    ("状態", ("状態",)),
    ("漏れ", ("漏れ", "欠落", "遅れ", "失念")),
    ("手順", ("手順", "工程", "置き場", "実装", "運用")),
    ("解釈", ("解釈", "読み替え", "前提", "取り違え", "方針誤認", "原則未照合")),
]
CLASS_NAMES = [c for c, _ in CLASSES] + [OTHER]
LEGEND = {"種類", "kind"}  # the format legend line "訂正：種類／置き場" is not a correction
FFFD = "�"
LOG_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$")
# "訂正：<kind>／<place>"; the header form "訂正：種類／置き場 ＝ <kind>／<place>" is also accepted.
TAG = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?訂正[：:]\s*(?:種類／置き場\s*[＝=]\s*)?([^／。「」\n]{1,40})／")
METRIC = re.compile(r"^m\.(\S+)=(-?\d+)$", re.M)


def read(path):
    """Return (text, problem). problem is None, 'not found' or 'unreadable: <reason>'."""
    p = Path(path)
    try:
        if p.stat().st_size > MAX_BYTES:
            return None, "unreadable: too large"
        return p.read_text(encoding="utf-8", errors="replace"), None
    except FileNotFoundError:
        return None, "not found"
    except OSError as e:
        return None, f"unreadable: {type(e).__name__}"


def classify(kind):
    for name, keys in CLASSES:
        if any(k in kind for k in keys):
            return name
    return OTHER


def resident_section(home):
    out = ["## Resident files (sum of the 6 files below, in characters; not tokens)", "",
           "| file | chars |", "|---|---|"]
    total, problems = 0, []
    for name in RESIDENT:
        text, prob = read(home / name)
        if prob is None:
            total += len(text)
            out.append(f"| {name} | {len(text)} |")
        else:
            out.append(f"| {name} | {prob} |")
            if prob != "not found":
                problems.append(f"{name}: {prob}")
    out.append(f"| **total** | **{total}** |")
    return out, total, problems


def daily_section(home, days, today):
    start = today - timedelta(days=days - 1)
    per_day, classes = {}, Counter()
    problems, skipped, fffd = [], 0, 0
    log_dir = home / "memory"
    names = []
    if log_dir.is_dir():
        try:
            names = sorted(log_dir.iterdir())
        except OSError as e:
            problems.append(f"memory/: unreadable: {type(e).__name__}")
    for p in names:
        m = LOG_NAME.match(p.name)
        if not m:
            continue
        try:
            d = date.fromisoformat(m.group(1))
        except ValueError:
            skipped += 1
            continue
        if not start <= d <= today:
            continue
        text, prob = read(p)
        if prob:
            problems.append(f"memory/{p.name}: {prob}")
            continue
        fffd += text.count(FFFD)
        n = 0
        for line in text.splitlines():
            t = TAG.match(line)
            if not t:
                continue
            kind = t.group(1).strip()
            if kind in LEGEND or kind.startswith("<"):
                continue
            classes[classify(kind)] += 1
            n += 1
        per_day[d] = n
    out = ["## Daily logs", ""]
    if not log_dir.is_dir():
        out.append("- memory/: not found")
    out += [f"- window: {start} .. {today} ({days} days; the last day is partial)",
            f"- log files read: {len(per_day)}",
            f"- correction tags (legend lines excluded): {sum(classes.values())}",
            "", "| class | count |", "|---|---|"]
    out += [f"| {c} | {classes[c]} |" for c in CLASS_NAMES]
    out += ["", "| date | corrections |", "|---|---|"]
    out += [f"| {d}{' (partial)' if d == today else ''} | {n} |" for d, n in sorted(per_day.items())]
    return out, {"per_day": per_day, "classes": classes, "problems": problems,
                 "skipped": skipped, "fffd": fffd}


def spike(per_day, today):
    """Compare the last full day with the mean of the other full days; None when no signal."""
    y = today - timedelta(days=1)
    if y not in per_day:
        return None
    others = [n for d, n in per_day.items() if d not in (y, today)]
    if len(others) < BASELINE_MIN_DAYS:
        return None
    mean = sum(others) / len(others)
    n = per_day[y]
    if n >= DAY_SPIKE_MIN and n > mean * DAY_SPIKE_RATIO:
        return f"WARN: {y} had {n} corrections (> {DAY_SPIKE_RATIO}x the mean {mean:.1f} of {len(others)} other days)"
    return None


def listing(home, title, pattern, label):
    names = sorted(str(p.relative_to(home)) for p in home.glob(pattern) if p.is_file())
    out = [f"## {title}", "", f"- {label}: {len(names)}" if names else f"- {label}: 0 (not found)"]
    return out, names


def diff_lines(cur, prev):
    out = []
    for k, v in cur.items():
        p = prev.get(k)
        if p == v:
            continue
        out.append(f"- {k}: {'-' if p is None else p} → {v}" + ("" if p is None else f" ({v - p:+d})"))
    return out or ["- no changes"]


def build(home, days, today, prev_text=None, prev_problem=None):
    home = Path(home).expanduser()
    res, total, res_problems = resident_section(home)
    daily, d = daily_section(home, days, today)
    skills_out, skills = listing(home, "Skills (workspace/custom-skills only)", "workspace/custom-skills/*/SKILL.md", "skills")
    skills_out += [f"  - {Path(s).parent.name}" for s in skills]
    goals_out, goals = listing(home, "Goals (GOAL.md files, any status)", "workspace/goals/*/GOAL.md", "goals")
    crons = set(home.glob("workspace/goals/*/crons/**/*.md")) | set(home.glob("workspace/cron.d/*.md"))
    cron_out = ["## Cron definition files", "",
                f"- definition files (.md): {len(crons)}  (files on disk, NOT live jobs; compare with muse.db job runs)"]
    metrics = {"resident_total": total, "corr_window": sum(d["classes"].values()), "skills": len(skills),
               "goals": len(goals), "cron_defs": len(crons),
               "unreadable": len(res_problems) + len(d["problems"]), "skipped_names": d["skipped"],
               "fffd": d["fffd"]}
    for c in CLASS_NAMES:
        metrics[f"class.{c}"] = d["classes"][c]
    for day, n in sorted(d["per_day"].items()):
        metrics[f"day.{day}"] = n

    prev = None if prev_text is None else {k: int(v) for k, v in METRIC.findall(prev_text)}
    warns = []
    problems = res_problems + d["problems"]
    if problems:
        joined = "; ".join(problems[:5])
        warns.append(f"WARN: unreadable: {len(problems)} file(s) could not be read ({joined}); the numbers are incomplete")
    if d["fffd"]:
        warns.append(f"WARN: {d['fffd']} undecodable character(s) (U+FFFD) in the logs read; check the file encoding")
    if d["skipped"]:
        warns.append(f"WARN: {d['skipped']} log file name(s) with an invalid date were skipped")
    if prev_problem:
        warns.append(f"WARN: previous report {prev_problem}; no diff")
    if prev and prev.get("resident_total"):
        p = prev["resident_total"]
        if total * 100 >= p * (100 + RESIDENT_GROWTH_PCT):
            warns.append(f"WARN: resident files grew {p} -> {total} chars (>= {RESIDENT_GROWTH_PCT}%)")
    s = spike(d["per_day"], today)
    if s:
        warns.append(s)
    info = []
    if s is None and len([x for x in d["per_day"] if x not in (today, today - timedelta(days=1))]) < BASELINE_MIN_DAYS:
        info.append(f"- spike check skipped: fewer than {BASELINE_MIN_DAYS} baseline days")

    cands = [f"- {c}: {d['classes'][c]} in the window" for c in CLASS_NAMES if d["classes"][c] >= CLASS_REPEAT]
    out = [f"# Muse insights metrics ({today})", "", "## Warnings", ""]
    out += [f"- {w}" for w in warns] or ["- none"]
    out += info + [""]
    for block in (res, [""], daily, [""], skills_out, [""], goals_out, [""], cron_out):
        out += block
    out += ["", "## Repeating classes (candidates for a rule, check or script)", ""] + (cands or ["- none"])
    out += ["", "## Diff vs previous report", ""]
    out += diff_lines(metrics, prev) if prev is not None else ["- no previous report given"]
    out += ["", "## Machine block (read by --prev; do not edit)", ""]
    out += [f"m.{k}={v}" for k, v in metrics.items()]
    return "\n".join(out) + "\n"


def selftest():
    today = date.today()
    day = lambda n: today - timedelta(days=n)
    tag = "- 訂正：種類／置き場 ＝ 確認漏れ／運用\n"
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        (home / "AGENTS.md").write_text("a" * 61_000, encoding="utf-8")
        mem = home / "memory"
        mem.mkdir()
        (mem / f"{today}.md").write_text(tag * 3 + "- 訂正：事実誤認／メモ\n- 訂正：種類／置き場\nplain\n", encoding="utf-8")
        (mem / f"{day(1)}.md").write_text("- 訂正：根拠誤認／x\n", encoding="utf-8")
        (mem / f"{day(30)}.md").write_text(tag, encoding="utf-8")
        (mem / f"{day(2)}.md").mkdir()                       # unreadable: a directory with a log name
        (mem / f"{day(3)}.md").write_bytes(b"\xff\n- \xe8\xa8\x82\xe6\xad\xa3\xef\xbc\x9a\xe4\xba\x8b\xe5\xae\x9f\xe8\xaa\xa4\xe8\xaa\x8d\xef\xbc\x8fz\n")
        (mem / "2026-02-30.md").write_text("x", encoding="utf-8")  # invalid date name
        (home / "workspace/custom-skills/demo").mkdir(parents=True)
        (home / "workspace/custom-skills/demo/SKILL.md").write_text("# demo\n", encoding="utf-8")
        (home / "workspace/goals/g1/crons").mkdir(parents=True)
        (home / "workspace/goals/g1/GOAL.md").write_text("# g\n", encoding="utf-8")
        (home / "workspace/goals/g1/crons/job.md").write_text("# j\n", encoding="utf-8")
        rep = build(home, 7, today)
        checks = ["| AGENTS.md | 61000 |", "| MEMORY.md | not found |", "m.corr_window=6", "m.class.漏れ=3",
                  "m.class.事実=2", "m.class.根拠=1", f"m.day.{today}=4", "m.skills=1", "m.goals=1",
                  "m.cron_defs=1", "m.skipped_names=1", "WARN: unreadable: 1 file(s)", "IsADirectoryError",
                  "U+FFFD", "invalid date", "| 漏れ | 3 |", "definition files (.md): 1",
                  "no previous report given", "- 漏れ: 3 in the window"]
        missing = [c for c in checks if c not in rep]
        missing += [f"leaked:{w}" for w in ("確認漏れ", "事実誤認") if w in rep]
        same = build(home, 7, today, prev_text=rep)
        if "- no changes" not in same:
            missing.append("diff-no-change")
        (home / "AGENTS.md").write_text("a" * 70_000, encoding="utf-8")
        grown = build(home, 7, today, prev_text=rep)
        for c in ("resident_total: 61000 → 70000 (+9000)", "WARN: resident files grew 61000 -> 70000"):
            if c not in grown:
                missing.append(c)
        if "previous report not found" not in build(home, 7, today, prev_text=None, prev_problem="not found"):
            missing.append("prev-problem")
        if "not found" not in build(Path(tmp) / "nope", 7, today):
            missing.append("empty-home not found")
    base = {day(5): 2, day(4): 2, day(3): 2}
    if spike({**base, day(1): 10}, today) is None:
        missing.append("spike-hit")
    if spike({**base, day(1): 3}, today) is not None or spike({day(1): 10}, today) is not None:
        missing.append("spike-false-positive")
    if (classify("事実誤認・過去経路の失念"), classify("状態誤認防止"), classify("方針変更")) != ("事実", "状態", OTHER):
        missing.append("classify")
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
    ap.add_argument("--prev", help="previous report file; its machine block is diffed against this run")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    prev_text, prev_problem = (None, None)
    if a.prev:
        prev_text, prev_problem = read(Path(a.prev).expanduser())
        if prev_problem:
            prev_text = None
    rep = build(a.home, max(a.days, 1), date.today(), prev_text, prev_problem)
    if a.out:
        Path(a.out).expanduser().parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).expanduser().write_text(rep, encoding="utf-8")
    else:
        sys.stdout.write(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
