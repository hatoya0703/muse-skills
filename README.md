# muse-skills

A collection of skills for Muse, a personal agent. Each skill lives in `skills/<name>/` as a `SKILL.md` plus optional scripts.

[日本語版](README.ja.md)

## muse-insights

Builds a retrospective report on recent agent use: usage patterns, friction, and concrete improvement proposals. It has two modes.

- **Daily, script only.** `scripts/insights.py` measures resident-file sizes (characters, not tokens), per-day correction counts by class, skill/goal counts and the number of cron definition files; it warns on unreadable files and on changes against the previous report, and prints a diff. No chat or log text is read.
- **Weekly, deep.** The agent adds muse.db aggregates and reads a budgeted sample of recent chats and the correction entries in the daily logs, then writes the full report. `scripts/deep_plan.py` decides, mechanically, which chats to read and how much (see below).

### Install

```
cp -r skills/muse-insights ~/workspace/custom-skills/
```

Requires Python 3.6 or later (standard library only).

### Use

Ask the agent for "insights", a usage review, or a friction analysis. To run the scripts by hand:

```
python3 skills/muse-insights/scripts/insights.py --days 7 --prev yesterday.md --out report.md
python3 skills/muse-insights/scripts/insights.py --selftest
python3 skills/muse-insights/scripts/deep_plan.py --chats chats.json --state deep-state.json
python3 skills/muse-insights/scripts/deep_plan.py --selftest
```

`insights.py` options: `--days N` (default 7), `--prev PATH`, `--out PATH`, `--home PATH` (default `~`). It reads these under the home directory; a missing item is "not found", an item that exists but cannot be read is "unreadable" with a warning at the top:

- `MEMORY.md` `AGENTS.md` `SOUL.md` `IDENTITY.md` `USER.md` `TOOLS.md`
- `memory/YYYY-MM-DD.md` (daily logs; correction lines of the form `訂正：<kind>／<place>`)
- `workspace/custom-skills/*/SKILL.md`, `workspace/goals/*/GOAL.md` (every goal, any status)
- `workspace/goals/*/crons/**/*.md`, `workspace/cron.d/*.md` (definition files, not live jobs)

The window is a rolling N days whose last day is partial, so compare the per-day table or the diff section. Correction kinds are mapped to seven classes by a keyword table at the top of the script.

### Deep analysis: sampling and budget

`deep_plan.py` takes a JSON list of chats (`chat`, `last`, `user_turns`) and an optional state file, and prints which chats to read and how many user+assistant turn pairs from each. It never sees message text.

| rule | value |
|---|---|
| message text fetched per run | 40,000 characters (everything fetched counts, kept or not) |
| chats per run | 10 at most |
| skipped | fewer than 2 user turns; unchanged since the last analysis (state file) |
| order | more user turns first, then newer, then id |
| per chat | budget ÷ chats ÷ 600 pairs, never more than the chat has |
| kept per message | first 400 characters (user), first 200 (assistant) |
| turn choice | first user turn, then correction-like turns (up to half), then newest |
| over budget | stop, list the rest as "not read (budget)"; a plan that fails or has no budget means the deep part is skipped and said so |

The values are initial settings, to be tuned on real runs.

### Comparison with Claude Code `/insights`

Claude Code's `/insights` is described here from third-party articles only; I could not find Anthropic documentation for its output items, and the articles disagree (the number of sessions analysed per run: 50 or 200; the model: Haiku or Opus; the number of sections: six to eight). Treat the left column as unverified.

| `/insights` item (third-party description) | muse-insights | verdict |
|---|---|---|
| Last 30 days, capped sessions per run, filters (subagent sessions, under 2 user messages, under 1 minute) | Last 7 days, 10 chats, 40,000 characters, under 2 user turns skipped | design difference (smaller budget) |
| Per-session extraction: goal, outcome, satisfaction, helpfulness, friction types, success, user's repeated instructions | Per-chat private notes: goal, outcome, friction class, what worked, repeated instruction, candidate | equivalent in aspects (not yet verified in a real run); no satisfaction or helpfulness score |
| Per-session cache so only new sessions are analysed | `deep-state.json` (chat id and time); unchanged chats are skipped; results are not cached | partly equivalent |
| Statistics: sessions, messages, duration, tokens, commits, active days, hours of day | Resident size, corrections by class and day, requests by route, cron runs; token and tool-call tables return no rows; no hour-of-day | **lacking** (no data source) |
| At a Glance (working / hindering / quick win / ambitious) | At a Glance, same four | equivalent |
| Project areas with session counts | Work areas with chats read per group | equivalent |
| Interaction style | Interaction style | equivalent |
| What works | What works | equivalent |
| Friction categories with examples | Seven classes with counts and generalized examples (no quotes, by design) | equivalent; quotes omitted on purpose |
| CLAUDE.md additions; features to try (MCP, skills, hooks, headless, task agents) | Resident-file additions; skills, cron jobs, sub-agents, rules; repeated instructions | equivalent in aspects (different targets) |
| On the Horizon | On the horizon | equivalent |
| Fun ending; interactive HTML charts | none; Markdown only | not implemented on purpose |
| Overlap of parallel sessions, response-time statistics | none | **lacking** (data source unverified) |
| Model used and run time | the agent's own model; weekly | unverified |

Verdict: the analysis aspects are covered, but "equivalent to `/insights`" cannot be claimed. The statistics block is lacking because of missing data sources, and the `/insights` side rests on unverified descriptions.

### Cron

Daily (script only):

```
Run scripts/insights.py for the last 7 days with the latest earlier daily report as --prev.
Save to ~/workspace/insights/<today>.md. Do not read chats or log text, and do not query the database.
Post a 3-5 line summary: what moved, then the escalated proposal if any.
```

Weekly (07:00-12:00):

```
Run the muse-insights skill in weekly mode (deep). Follow its coverage-line and budget rules.
Save to ~/workspace/insights/weekly-<today>.md. Update deep-state.json and proposals.md.
Post a 3-5 line summary and the link.
```

### Privacy

Everything runs on local data and the scripts make no network calls. Their output contains file names, counts, chat ids and times (the planner), and the names of seven fixed correction classes; free-text kind labels and message text never pass through them. The only file a script writes is the one given by `--out`. In the weekly mode the agent reads message text, so the skill tells it to keep that text out of every file and out of the report: examples are generalized, with no proper nouns, quotes, chat titles or ids. That is an instruction to the agent, not something a script enforces. `deep-state.json` and `proposals.md` are local state files; do not publish them.

## License

MIT. See `LICENSE`.
