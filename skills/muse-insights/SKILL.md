# muse-insights — usage patterns, friction analysis, improvement proposals

Build a retrospective report on how the agent has been used: what works, where friction piles up, what to change. A Muse-side counterpart to a coding-agent "insights" review, written around Muse's own data.

## Modes

- **Daily (script only).** Runs `scripts/insights.py`, diffs against the previous report, posts a short summary. It reads no chats, no daily-log text, and does not query muse.db.
- **Weekly (deep).** The full procedure below: script numbers, muse.db aggregates, sampled chats, correction entries, a written report. Run it once a week in the morning (07:00–12:00), or when the user asks for "insights", a usage review, or a friction analysis.

Why not deep every day: the window is a rolling 7 days, so a daily deep run would re-read about 6/7 of the same conversations, at the cost of one long agent run each day. Per-chat state (below) removes most of that overlap, but a weekly cadence still gives the clearest signal.

## Daily procedure

`python3 scripts/insights.py --days 7 --prev ~/workspace/insights/<latest earlier daily report>.md --out ~/workspace/insights/YYYY-MM-DD.md`

Options: `--days N` (default 7), `--prev PATH`, `--out PATH` (default stdout), `--home PATH` (default `~`), `--selftest`.

The report starts with **Warnings**; read them first:

- `unreadable` means a file exists but could not be read (permission, encoding, too large). The numbers are incomplete: say so in the report and as the first line of the chat summary. Never present an incomplete report as normal.
- `not found` (simply absent) is not an error.
- Correction-tag lines that are only the format legend are ignored; the rest are counted by class (事実, 根拠, 状態, 手順, 漏れ, 解釈, その他). The free-text kind label is never printed.

Reading the numbers:

- Resident total is the sum of six files in characters, not tokens, and excludes other start-up text (skill descriptions, today's log). There is no absolute threshold; growth of 5% or more vs the previous report warns.
- The window is a rolling 7 days and its last day is partial. Compare the per-day table or the **Diff vs previous report**, never two window totals.
- "Cron definition files" counts `.md` files on disk, not live jobs. Goals counts every `GOAL.md` regardless of status. Skills counts `workspace/custom-skills` only.

Chat summary (three to five lines): what moved since the previous report (diff and Warnings); if `~/workspace/insights/proposals.md` has an escalated proposal, it goes first. If nothing moved and nothing is escalated, one line saying so. Link to the saved file.

## Weekly procedure

### W1. Script numbers

Run the daily command. Save to `~/workspace/insights/weekly-YYYY-MM-DD.md`; use the previous weekly report as `--prev`.

### W2. Runtime numbers (muse.db, through the muse.db tool)

Query the last 7 days only. Inspect the schema first; table names are examples. Heavy views can time out: if a query times out or returns nothing, write "no data (reason)" in the report. Never guess a figure and never fill a gap from memory.

- Requests by route (e.g. `runtime.requests`): counts per route and per day.
- Cron runs (e.g. `scheduler.job_runs`): succeeded, failed, skipped. Reconcile live jobs with the script's "cron definition files" and report the gap.
- Token usage, tool calls, compactions, sub-agent spawns: query them; if they return 0 rows, say "no data" (do not say "zero usage").

### W3. Sample the chats (budgeted)

Budget for message text fetched in one run: **40,000 characters** (everything fetched counts, kept or not), at most **10 chats**, from the last 7 days. Never pour whole chats into the context.

1. List the chats active in the window with the chat listing tool. Do not read any chat body to count turns.
   - Skip chats the listing marks as internal (handoffs, scheduled-job deliveries). The Muse chat listing has no origin field, so in practice: every listed chat is a user chat, but its newest turns are mostly internal handoffs and job deliveries — that is handled in step 3, not by exclusion here.
   - Write `chats.json` as `[{"chat": "<id>", "last": "<ISO time>", "user_turns": <n>}]`. If the listing gives a user-turn or message count, use it.
   - If it gives no count (the Muse listing does not), write `"user_turns": 99` for every chat. 99 means "unknown", not data: the plan then ranks by recency only and cannot drop short chats. Drop a chat after reading it if it has fewer than 2 user-written messages, and put "user_turns unknown" in the coverage line.
2. `python3 scripts/deep_plan.py --chats chats.json --state ~/workspace/insights/deep-state.json`
   - It drops chats with fewer than 2 user turns and chats unchanged since their last analysis, ranks the rest by user turns (more first), then newer, then id, and keeps the top 10.
   - It gives each chat a quota of user+assistant turn pairs (budget ÷ chats ÷ 600, never more than the chat has).
   - Warnings: if the budget is too small or the plan failed, state it in the report and skip W3 and W5's chat part. Do not read chats "anyway".
3. For each selected chat, in rank order, read it with the chat read tool, newest part first and bounded, and choose turns by this rule until the quota is full:
   - (a) the first user turn after the chat's previous analysis time ("analysed up to"; if none, the chat's first user turn);
   - (b) user turns that look like a correction or complaint (違う, ちがう, そうじゃ, 訂正, やり直, だめ, ダメ, なんで, 前も, また, さっき言った), up to half of the quota;
   - (c) the newest remaining user turns.
   Take each chosen user turn with the assistant reply right after it. Keep the first 400 characters of the user message and the first 200 of the reply. Put them in chronological order. Stop reading a chat when its quota is full.
   Read each selected chat once, in one bounded call of at most 2 × (pairs) newest turns. Do not probe chats the plan did not select. Only messages written by the user, and the assistant reply right after each, count as turns; discard handoff and job-delivery messages from the notes. The read tool has no character cap and no author filter, so a single internal handoff can be tens of thousands of characters: count it against the budget in full.
4. The budget counts every character fetched, including messages you then discard. When the fetched total reaches the budget, stop and list the unread chats as "not read (budget)". Do not trim silently.
5. For each chat read, keep short private notes in the context only (never write message text to any file): goal, outcome (done / partial / failed / unknown), friction class if any (use the seven classes above), what worked, an instruction the user repeated, a candidate for a skill, cron job or rule. Then drop the text.

### W4. Correction entries from the daily logs

The script gives counts per class. Read the correction entries in `~/memory/YYYY-MM-DD.md` only for the two most frequent classes and any class under "Repeating classes", at most 20 entries per class, each cut to 200 characters.

### W5. Write the report

Start with a **coverage line**: chats read of chats listed, pairs read, characters used of the budget, chats not read and why, and every "no data" item from W2. Without it the report is not finished.

Order:

1. **At a Glance** — what is working, what is getting in the way, a quick win, an ambitious improvement. Base them on the Warnings, the diff and the notes, not on a fixed pattern.
2. **Numbers** — script and muse.db figures in one compact table; gaps marked "no data".
3. **Work areas** — four to five groups from the chat notes and goals, with the number of chats read in each.
4. **Interaction style** — how requests arrive, how much steering is needed, how corrections happen.
5. **What works** — up to three, each tied to a chat group.
6. **Friction analysis** — classes, most frequent first. For each: count and change, up to two generalized examples (below), and whether a rule, a check or a script would have prevented it.
7. **Suggestions** — (a) ready-to-paste additions for resident files (name the file; prefer moving detail into a skill over growing resident files); (b) features to try: skills, cron jobs, sub-agents, rules that would remove a friction class; (c) instructions the user repeated in several chats.
8. **On the horizon** — up to three ambitious directions, each with a one-line first step.
9. **Next actions** — at most five, each with an owner and a size (small / medium / large).

Examples are **generalized**: no proper nouns (people, companies, products, projects, URLs, amounts, IDs, file paths), no chat titles or ids (write "chat A", "chat B"), no quoted text, no secrets. Describe the kind of mistake and the step where it happened. Before saving, re-read the draft for these once.

### W6. State

After the report is saved: put the `state-json:` line from the plan into `~/workspace/insights/deep-state.json` (delete the chats you did not read first), then update `proposals.md`. That file holds only chat ids and timestamps; never put it in a public repository.

## Rules

- Numbers come from measurements only. Label inference as "inference", apart from measured figures.
- Never copy personal information, credentials or message bodies into the report or into any file.
- Do not edit resident files. Proposals only; the user decides. (An instruction to you; the scripts write only to `--out`.)

## Proposal state

Keep `~/workspace/insights/proposals.md` (the only proposal state; not a resident file). One line per proposal:

`- [open|adopted|rejected|hold] <short id> | first seen YYYY-MM-DD | last listed YYYY-MM-DD | listed N times | one-sentence proposal`

- New: add as `open` and list it.
- `rejected`: do not list again unless its class count has risen by half or more since the rejection; then list it once as "reconsider" with both numbers.
- `hold`: list again only after 14 days.
- `adopted`: do not list. After 7 days check the class count; if it did not fall, mark "no effect seen" and list once.
- An `open` proposal listed in two weekly reports in a row without a decision is **escalated**: first line of the next chat summary, "needs a decision". Update the state as soon as the user answers.
- No generic proposal ("turn it into a rule") without saying which rule, which file, and which example it would have caught.

## Weekly chat summary

Three to five lines: the coverage line in short form, what changed since the last weekly report, the top proposal or the escalated one, and the link to the saved file. If any Warning is `unreadable` or the deep part was skipped, say so first.
