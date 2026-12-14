# muse-skills

A collection of skills for Muse, a personal agent. Each skill lives in `skills/<name>/` as a `SKILL.md` plus optional scripts.

[日本語版](README.ja.md)

## muse-insights

Builds a retrospective report on recent agent use: usage patterns, friction, and concrete improvement proposals. It combines three sources:

- A bundled script (`scripts/insights.py`) that measures resident-file sizes (characters, not tokens), per-day correction counts by class, skill/goal counts and the number of cron definition files, warns on unreadable files and on changes against the previous report, and prints a diff.
- Database aggregates (tokens, tool calls, sub-agents, cron runs) that the agent fetches with its own database tool.
- The agent's reading of the daily logs, to classify friction.

The report covers: At a Glance, numbers, work areas, interaction style, friction analysis, features to try, proposals (with a tracked state: open, adopted, rejected, hold), and next actions.

### Install

```
cp -r skills/muse-insights ~/workspace/custom-skills/
```

Requires Python 3.6 or later (standard library only).

### Use

Ask the agent for "insights", a usage review, or a friction analysis. To run the metrics script by hand:

```
python3 skills/muse-insights/scripts/insights.py --days 7
python3 skills/muse-insights/scripts/insights.py --days 7 --prev yesterday.md --out report.md
python3 skills/muse-insights/scripts/insights.py --selftest
```

Options: `--days N` (default 7), `--prev PATH` (previous report, for the diff), `--out PATH` (default stdout), `--home PATH` (default `~`).

The script expects these under the home directory. A missing item is shown as "not found"; an item that exists but cannot be read is shown as "unreadable" with a warning at the top of the report.

- `MEMORY.md` `AGENTS.md` `SOUL.md` `IDENTITY.md` `USER.md` `TOOLS.md`
- `memory/YYYY-MM-DD.md` (daily logs; correction lines of the form `訂正：<kind>／<place>`)
- `workspace/custom-skills/*/SKILL.md`, `workspace/goals/*/GOAL.md` (every goal, any status)
- `workspace/goals/*/crons/**/*.md`, `workspace/cron.d/*.md` (counted as definition files, not as live jobs)

Notes on the numbers: the window is a rolling N days whose last day is partial, so compare the per-day table or the diff section rather than two window totals. Correction kinds are mapped to seven classes by a keyword table at the top of the script.

### Daily cron

```
Run the muse-insights skill for the last 7 days.
Save the report to ~/workspace/insights/<today>.md, passing the latest earlier
report as --prev. Keep proposal state in ~/workspace/insights/proposals.md.
Post only a 3-5 line summary in chat: what moved, then the top proposal.
```

### Privacy

Everything runs on local data and the script makes no network calls. Its output contains file names, counts, and the names of seven fixed correction classes. It does not copy the free-text kind labels or any file contents. The only file the script writes is the one given by `--out`. The skill tells the agent to keep personal information out of reports (examples are generalized, with no proper nouns) and to propose, not apply, edits to resident files; that part is an instruction to the agent, not something the script enforces.

## License

MIT. See `LICENSE`.
