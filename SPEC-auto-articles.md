# SPEC — auto-articles: daily automated edition for sadaalarz.com

**For the implementing agent:** read `CLAUDE.md` + `AGENTS.md` in this repo
first. `auto_articles.py` already exists and is ~90% complete — **continue it,
do not rewrite**. The only missing piece: its `gen()` function currently calls
the Claude CLI (which hit a weekly credit limit). Replace it with a direct
Anthropic API call. Everything else — selection, blocklists, file writing,
dedup, .bat, this spec — is already designed. Verify what exists before
touching anything.

## Goal

Every morning at **6:00 AM Montreal time**, the newspaper publishes **7 new
articles** automatically:

- **5 "local subjects"** — Quebec / Canada / diaspora items (Canadian press
  sources preferred)
- **2 "topics"** — community events + notable Canadian-press stories

Each article is written in **3 languages** as three files:

```
articles/<slug>.md      # Arabic (default)
articles/<slug>.fr.md   # French
articles/<slug>.en.md   # English
```

## Article file format (exact)

```markdown
---
title: العنوان بالعربية
section: society            # see section table in build.py
date: 2026-12-15            # today's date YYYY-MM-DD
author: صدى الأرز — متابعة
summary: سطر تلخيصي واحد.
---

4–5 short paragraphs of body text (plain markdown paragraphs).

> المصدر: <source outlet name>
```

Sections: `politics` سياسة · `society` مجتمع · `activities` أنشطة ·
`lebanese-canada` لبنانيون في كندا · `lebanon` لبنان · `opinion` رأي.
Local subjects → `society` or `lebanese-canada`; event topics → `activities`.

**NEVER generate opinion pieces** — the opinion section is reserved for
Hicham's own signed Sunday column.

## Editorial rules (HARD — Hicham's exact requirements)

1. **Wire-dispatch tone only**: who/what/when/where. The event exactly as it
   is. "No spices."
2. **No evaluative language**: no adjectives/adverbs of judgment (not
   "controversial", "brave", "shameful", "allegedly"). The text must be
   impossible to read as praise OR attack — no wording that makes any reader
   happy or angry about any side.
3. **No analysis, implications, predictions, conclusions.**
4. Do not mention the source outlet in the title, summary, or opening paragraphs — place the source attribution in the last sentence of the article.
5. For conflict/dispute stories: state each side's position in the same dry
   tone — nothing more.
6. Every article ends with a source-credit line.

## Source blocklist (must never feed articles)

- `mtv`, `manar`, `المنار`, `tayyar`, `otv`, `nbn`, `al-akhbar`,
  `al akhbar`, `الأخبار`, `kataeb`, `الكتائب`, `lebanese forces`,
  `القوات`, `sawt beirut`, `al mayadeen`, `الميادين`, `new tv`, `الجديد`
- Topic blocklist: `isis`, `daesh`, `داعش`, `beheading`, `porn`, `nazi`,
  `نازي`, `مذبحة` — skip such items entirely.

## Input data — already produced by `press_scan.py`

`press/seen.tsv` — one row per scanned item:
`url<TAB>date(YYYY-MM-DD)<TAB>source-outlet-name<TAB>title`

Candidates: `date` within last 2 days, not in blocklists, not already in
`auto/used.tsv`. Sort freshest first, prefer Canadian-outlet sources for the
"local" picks (match title against keywords: quebec, montréal, canada,
laval, lebanese, libanais, diaspora, community, immigrant...).

## Generation — Anthropic API (replaces the claude CLI call)

- Key: `ANTHROPIC_API_KEY` in `C:\Users\hisha\outils-ventes\.env` OR
  `career-agent\chatbot\.env` (both exist — read with regex
  `ANTHROPIC_API_KEY\s*=\s*(.+)`, strip quotes; `.env` line 2 is malformed —
  never `source` it).
- Endpoint: `POST https://api.anthropic.com/v1/messages`,
  headers `x-api-key`, `anthropic-version: 2023-06-01`, JSON
  `{"model": "<model>", "max_tokens": 4000, "messages":[{"role":"user","content": brief}]}`.
  Model: check `career-agent\chatbot\main.py` for the model it already uses
  (reuse the same; else `claude-haiku-4-5-20251001` — cheap and sufficient
  for wire briefs).
- Call via `curl.exe` with a browser User-Agent (Cloudflare blocks bare
  Python requests elsewhere in this infra — same rule here).
- The `BRIEF` prompt template already exists in `auto_articles.py` (the
  wire-dispatch version with the format `===SLUG===/===AR===/===FR===/===EN===`
  markers) — reuse it verbatim.
- Parse the 4 marked sections; `write_article()` already writes the three
  .md files. On API failure: skip that topic, log, continue — the morning
  must never crash.
- 5-second sleep between calls.

## Dedup + audit

- `auto/used.tsv` — append each used source URL (already implemented).
- `auto/morning.md` — one-line-per-article audit log (already implemented).

## Scheduling — CRITICAL PATH BUG (already solved, reuse)

**The OneDrive path contains Arabic (سطح المكتب) and gets mangled in Task
Scheduler actions.** All tasks must run through the ASCII junction:

- `C:\hisha-dev` → `C:\Users\hisha\OneDrive\سطح المكتب\hisham\devin`
- Register with pure-ASCII paths:
  `C:\hisha-dev\sadaaalarz\auto-articles.bat`, wd `C:\hisha-dev\sadaaalarz`
- PowerShell registration script must be ASCII-only inside (paths via
  junction, no Arabic literals — if a script needs the real path, build it
  from `[char]` escapes; see the deleted `_junction.ps1` pattern in git
  history, commit `tasks: re-register via ASCII junction`).
- Trigger: `New-ScheduledTaskTrigger -Daily -At 6:00AM`, task name
  `sadaaalarz-auto-articles`.

## auto-articles.bat (exists — verify it matches)

```
press_scan.py -> auto_articles.py -> build.py -> git add/commit/push
```

## run-scan.bat conflict note

`run-scan.bat` (7:05 AM) also runs build+push — harmless overlap: the 6 AM
auto edition lands first; the 7:05 job rebuilds and pushes the same docs.
Leave both.

## Acceptance test

1. `python auto_articles.py` completes without crash and produces ≤7 slugs
   × 3 files in `articles/` (fewer is OK if fewer clean candidates exist).
2. Each file: valid front-matter, neutral body, source-credit line, no
   blocklisted source used.
3. `python build.py` → `docs/` rebuilds; new articles appear on the three
   homepages and in `sitemap.xml`.
4. `git log` shows the auto commit pushed to main.
5. `Get-ScheduledTask sadaaalarz-auto-articles` shows ASCII Execute path +
   6:00 daily trigger; `Start-ScheduledTask` → `LastTaskResult 0` and
   `auto-articles.log` exists.

## Do NOT

- Edit `docs/` by hand (generated).
- Put API keys in files tracked by git (read from `.env` at runtime only).
- Generate opinion/criticism content — Sunday column is Hicham's.
- Change the trilingual file convention or section slugs.
