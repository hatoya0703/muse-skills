# muse-skills

A collection of skills for Muse, a personal agent. Each skill lives in `skills/<name>/` as a `SKILL.md` plus optional scripts.

[日本語版](README.ja.md)

## muse-insights

Builds a retrospective report on recent agent use: usage patterns, friction, and concrete improvement proposals. It combines three sources:

- A bundled script (`scripts/insights.py`) that measures resident-file sizes, daily-log volume, correction tags by kind, skill/goal/cron counts, and applies simple threshold rules.
- Database aggregates (tokens, tool calls, sub-agents, cron runs) that the agent fetches with its own database tool.
- The agent's reading of the daily logs, to classify friction.

The report covers: At a Glance, numbers, work areas, interaction style, friction analysis, features to try, copy-paste additions for `AGENTS.md` / `MEMORY.md`, and next actions.

### Install

Copy the skill into your agent's custom-skills folder:

```
cp -r skills/muse-insights ~/workspace/custom-skills/
```

Requires Python 3 (standard library only).

### Use

Ask the agent for "insights", a usage review, or a friction analysis. To run the metrics script by hand:

```
python3 skills/muse-insights/scripts/insights.py --days 7
python3 skills/muse-insights/scripts/insights.py --days 14 --out report.md
python3 skills/muse-insights/scripts/insights.py --selftest
```

Options: `--days N` (default 7), `--out PATH` (default stdout), `--home PATH` (default `~`).

The script expects these under the home directory and reports "not found" for anything missing:

- `MEMORY.md`, `AGENTS.md`, `SOUL.md`, `IDENTITY.md`, `USER.md`, `TOOLS.md`
- `memory/YYYY-MM-DD.md` (daily logs; correction lines of the form `訂正：<kind>／<place>`)
- `workspace/custom-skills/*/SKILL.md`, `workspace/goals/*/GOAL.md`
- `workspace/goals/*/crons/**/*.md`, `workspace/cron.d/*.md`

### Daily cron

Add a scheduled job whose instruction is along these lines:

```
Run the muse-insights skill for the last 7 days.
Save the report to ~/workspace/insights/<today>.md, including a
day-over-day comparison with the previous report.
Post only a 3-5 line summary in chat.
```

### Privacy

Everything runs on local data. The script makes no network calls and emits only file names, counts, and short correction-category labels, never file contents. The skill instructs the agent to keep personal information out of reports and to propose, not apply, edits to resident files.

## License

MIT. See `LICENSE`.
