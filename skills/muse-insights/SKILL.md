# muse-insights — usage patterns, friction analysis, improvement proposals

Build a retrospective report on how the agent has been used recently: what works, where friction piles up, and what to change. It is a Muse-side counterpart to a coding-agent "insights" review, written from scratch around Muse's own data.

## When to run

- The user asks for "insights", a usage-pattern review, or a friction analysis.
- A daily task calls this skill (see "Daily operation").

## Procedure

### 1. Quantitative metrics (script)

Run the bundled script from the skill directory:

`python3 scripts/insights.py --days 7`

Options: `--days N` (default 7), `--out PATH` (default stdout), `--home PATH` (default `~`), `--selftest`.

It reports resident-file sizes and their total, daily-log counts and correction-tag breakdown, the skill list, goal count, cron-definition count, threshold warnings, and rule-based suggestions. Files that do not exist are reported as "not found"; do not treat that as an error.

### 2. Runtime numbers (muse.db)

The script cannot read the database. Query it through the muse.db tool for the last 7 days:

- Token usage per day and per model (e.g. `agent.token_usage`).
- Tool-call counts, failure rate, and the slowest tools (e.g. `runtime.tool_calls`).
- Sub-agent spawns and their outcomes.
- Cron runs: count, failures, skipped runs (e.g. `scheduler.job_runs`).

Those table names are examples. Inspect the schema first and adapt; if a table is missing, say so in the report instead of guessing.

### 3. Classify friction from the daily logs

Read the correction and complaint entries in `~/memory/YYYY-MM-DD.md` for the window. Correction tags look like `訂正：種類／置き場` (kind / where the fix belongs). Group them into classes such as:

- factual error or wrong premise
- missed step or missing follow-up
- misread instruction
- state not verified before reporting
- rule existed but was not applied

For each class, note the count, one representative example in your own words, and whether a standing rule, a check, or a script would have prevented it.

### 4. Write the report

Use this order:

1. **At a Glance** — four short items: what is working, what is getting in the way, a quick win, an ambitious improvement.
2. **Numbers** — script and muse.db figures, as a compact table.
3. **Work areas** — what the time went to (goals, skills, cron jobs), with rough shares.
4. **Interaction style** — how requests arrive, how much steering is needed, how corrections happen.
5. **Friction analysis** — the classes from step 3, most frequent first.
6. **Features and new ways to use** — existing skills, cron jobs, or sub-agents that would remove a friction class; new ones worth building.
7. **Proposed additions to resident files** — ready-to-paste text for `AGENTS.md` / `MEMORY.md`. Keep each proposal short, state which file it goes to, and prefer moving detail into a skill over growing resident files.
8. **Next actions** — at most five, each with an owner and a size (small / medium / large).

## Rules

- Numbers come from measurements only. Label anything inferred as "inference" and keep it apart from measured figures.
- Do not copy personal information, credentials, or message bodies into the report. Refer to files by name and describe incidents in general terms.
- Do not edit resident files yourself. Proposals only; the user decides.

## Daily operation

- Save the report to `~/workspace/insights/YYYY-MM-DD.md`.
- Include a day-over-day comparison against the previous report in that folder (resident total, correction count, tool failures, cron failures). If there is no previous report, say so.
- Post only a short summary in chat: three to five lines with the headline numbers and the top proposal. Link to the saved file instead of pasting it.
