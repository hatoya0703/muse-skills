# muse-insights — usage patterns, friction analysis, improvement proposals

Build a retrospective report on how the agent has been used recently: what works, where friction piles up, and what to change. It is a Muse-side counterpart to a coding-agent "insights" review, written from scratch around Muse's own data.

## When to run

- The user asks for "insights", a usage-pattern review, or a friction analysis.
- A daily task calls this skill (see "Daily operation").

## Procedure

### 1. Quantitative metrics (script)

From the skill directory, with the previous report if one exists:

`python3 scripts/insights.py --days 7 --prev ~/workspace/insights/<latest earlier report>.md --out ~/workspace/insights/YYYY-MM-DD.md`

Options: `--days N` (default 7), `--prev PATH`, `--out PATH` (default stdout), `--home PATH` (default `~`), `--selftest`.

The report starts with **Warnings**. Read them first:

- `unreadable` means a file exists but could not be read (permission, encoding, too large). The numbers are then incomplete. Say so in the report and in the chat summary; never present an incomplete report as normal.
- `not found` (a file or folder simply absent) is not an error.
- The script ignores correction-tag lines that are only the format legend, and counts the rest by class (事実, 根拠, 状態, 手順, 漏れ, 解釈, その他). It never prints the free-text kind label.

Numbers to know before interpreting them:

- Resident total is the sum of six files in characters. It is not tokens, and it does not include other text loaded at start-up (skill descriptions, today's log). There is no absolute threshold: a growth of 5% or more against the previous report triggers a warning.
- The window is a rolling 7 days and the last day is partial. Compare per-day counts (the table) or the script's **Diff vs previous report**, not two window totals.
- "Cron definition files" counts `.md` files on disk. It is not the number of live jobs.
- Goals counts every `GOAL.md` regardless of status. Skills counts `workspace/custom-skills` only.

### 2. Runtime numbers (muse.db)

The script cannot read the database. Query it through the muse.db tool for the last 7 days:

- Token usage per day and per model (e.g. `agent.token_usage`).
- Tool-call counts, failure rate, and the slowest tools (e.g. `runtime.tool_calls`).
- Sub-agent spawns and their outcomes.
- Cron runs: count, failures, skipped runs (e.g. `scheduler.job_runs`). Reconcile the number of live jobs with the script's "cron definition files" and report the gap.

Those table names are examples. Inspect the schema first and adapt; if a table is missing, say so in the report instead of guessing.

### 3. Classify friction from the daily logs

The script already gives counts per class. Read the correction entries in `~/memory/YYYY-MM-DD.md` only for the two most frequent classes and for any class listed under "Repeating classes". For each class write:

- the count and its change (from the script's diff),
- one representative example, **generalized**: no proper nouns (people, companies, products, projects, URLs, amounts, IDs, file paths) and no quoted text; describe the kind of mistake and the step where it happened,
- whether a standing rule, a check, or a script would have prevented it.

### 4. Write the report

Use this order:

1. **At a Glance** — four short items: what is working, what is getting in the way, a quick win, an ambitious improvement. Base them on the Warnings and the diff, not on a fixed pattern.
2. **Numbers** — script and muse.db figures, as a compact table.
3. **Work areas** — what the time went to (goals, skills, cron jobs), with rough shares.
4. **Interaction style** — how requests arrive, how much steering is needed, how corrections happen.
5. **Friction analysis** — the classes from step 3, most frequent first.
6. **Features and new ways to use** — existing skills, cron jobs, or sub-agents that would remove a friction class; new ones worth building.
7. **Proposals** — see "Proposal state" below. For resident files, give ready-to-paste text and name the target file; prefer moving detail into a skill over growing resident files.
8. **Next actions** — at most five, each with an owner and a size (small / medium / large).

## Rules

- Numbers come from measurements only. Label anything inferred as "inference" and keep it apart from measured figures.
- Do not copy personal information, credentials, or message bodies into the report. Refer to files by name; describe incidents in general terms (step 3).
- Do not edit resident files yourself. Proposals only; the user decides. (This is an instruction to you; the script itself writes only to `--out`.)

## Proposal state

Keep `~/workspace/insights/proposals.md` (this file is the only state; it is not a resident file). One line per proposal:

`- [open|adopted|rejected|hold] <short id> | first seen YYYY-MM-DD | last listed YYYY-MM-DD | listed N times | one-sentence proposal`

- New proposal: add as `open` and list it.
- `rejected`: never list it again, unless its class count has risen by half or more since the rejection; then list it once as "reconsider" with both numbers.
- `hold`: list again only after 14 days.
- `adopted`: do not list. After 7 days, check the class count; if it did not fall, mark it "no effect seen" and list it once.
- An `open` proposal listed three reports in a row without a decision is **escalated**: it goes first in the chat summary as "needs a decision (3rd report)". When the user answers, update the state at once.
- Do not generate a generic proposal ("turn it into a rule") without saying which rule, which file, and which example it would have caught.

## Daily operation

- Save the report to `~/workspace/insights/YYYY-MM-DD.md` and pass the latest earlier report as `--prev`. If there is none, say so.
- Chat summary: three to five lines. Only what moved since the previous report (from the diff and Warnings), then the top proposal or the escalated one. If any Warning is `unreadable`, it is the first line. If nothing moved and nothing is escalated, send one line saying so. Link to the saved file instead of pasting it.
