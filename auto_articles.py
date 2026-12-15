#!/usr/bin/env python3
"""Auto-generate the daily edition: pick topics from the press scan, draft
neutral trilingual articles via the Claude CLI, write articles/*.md.

Selection (per run):
- 5 local subjects   — Quebec / Canada / diaspora items, Canadian sources first
- 2 topics           — community events + notable Canadian-press stories

Blocked sources: MTV, Al Manar, and party-affiliated outlets (tayyar, OTV,
NBN, Al-Akhbar, Kataeb, Lebanese Forces) — no platform for any party.
Every article carries a source-credit line; wording is ours.

Tracks used URLs in auto/used.tsv so a story is never covered twice.
Stdlib + `claude` CLI only.
"""
import re, sys, html, subprocess, time
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).parent
SEEN = ROOT / "press" / "seen.tsv"
USED = ROOT / "auto" / "used.tsv"
OUT = ROOT / "auto" / "morning.md"
CLAUDE = r"C:\Users\hisha\.local\bin\claude.exe"

N_LOCAL = 5
N_TOPICS = 2
MAX_AGE_DAYS = 2

# source names (lowercase substring) that must never feed articles
SOURCE_BLOCK = [
    "mtv", "manar", "المنار", "tayyar", "otv", "nbn", "al-akhbar", "al akhbar",
    "الأخبار", "kataeb", "الكتائب", "lebanese forces", "القوات", "sawt beirut",
    "jabal tv", "nour tv", "al mayadeen", "الميادين", "new tv", "الجديد",
]
# topic keywords that kill a candidate (extremist/graphic/partisan-appeal)
TOPIC_BLOCK = [
    "isis", "daesh", "داعش", "beheading", "sex tape", "rape ", "porn",
    "قتيل", "مذبحة", "نازي", "nazi",
]

LOCAL_KEYS = [
    "quebec", "québec", "montreal", "montréal", "canada", "canadian", "ottawa",
    "laval", "toronto", "diaspora", "libanais", "lebanese", "immigrant",
    "communauté", "community", "مونتريال", "كيبيك", "كندا",
]
EVENT_KEYS = [
    "festival", "fête", "event", "événement", "marché", "market", "concert",
    "expo", "exhibition", "celebrat", "célébr", "iftar", "festival", "gala",
    "vernissage", "spectacle", "مهرجان", "نشاط",
]


def rows():
    if not SEEN.exists():
        return []
    out = []
    for line in SEEN.read_text(encoding="utf-8").splitlines():
        p = line.split("\t")
        if len(p) >= 4:
            out.append({"url": p[0], "date": p[1], "source": p[2], "title": p[3]})
    return out


def blocked(r):
    s = (r["source"] + " " + r["title"]).lower()
    return (any(b in s for b in SOURCE_BLOCK)
            or any(b in s for b in TOPIC_BLOCK))


def pick(cands, keys, n):
    chosen = []
    for r in cands:
        hay = (r["title"] + " " + r["source"]).lower()
        if any(k in hay for k in keys):
            chosen.append(r)
            if len(chosen) == n:
                break
    return chosen


def slugify(title):
    t = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return t[:60] or "article"


BRIEF = """You are a wire-service reporter for "Sadaa Alarz" (صدى الأرز), an
independent Lebanese-Canadian newspaper — non-partisan, secular.

Write a short NEWS BRIEF about this item. Report the event exactly as it
is — like a wire dispatch: who, what, when, where. NO SPICES:

- No evaluative adjectives, no adverbs of judgment (no "controversial",
  "brave", "shameful", "so-called", "allegedly brutal"...)
- No framing that would make any reader happy OR angry — the text must be
  impossible to read as praise or as attack on any party, sect, or side
- No analysis, no implications, no predictions, no conclusions
- Attribute every claim to its source («قال»، «أعلن»، «بحسب» + name/outlet)
- If the item concerns a conflict or a political dispute, state each side's
  position in the same dry tone, in the order reported — nothing more

ITEM
Title: {title}
Source outlet: {source}
Date: {date}
Section to file under: {section}

OUTPUT FORMAT — exactly this, nothing else:
===SLUG===
<ascii-slug>
===AR===
<title: Arabic headline — plain, factual>
<body: 4-5 short paragraphs in Modern Standard Arabic, wire-dispatch tone>
===FR===
<title: French headline — plain, factual>
<body: same brief in French>
===EN===
<title: English headline — plain, factual>
<body: same brief in English>

Rules: 60-100 words per paragraph max; do not invent names, numbers or quotes
not in the item; the last paragraph in each language credits the source
(e.g. «المصدر: {source}» / «Source : {source}» / «Source: {source}»)."""


def gen(item, section):
    brief = BRIEF.format(title=item["title"], source=item["source"],
                         date=item["date"], section=section)
    try:
        r = subprocess.run([CLAUDE, "-p", brief], capture_output=True,
                           text=True, timeout=300, cwd=str(ROOT))
        return r.stdout
    except Exception as e:
        print(f"  ! claude failed: {e}")
        return ""


def split_parts(txt):
    parts = {}
    for m in re.finditer(r"===\s*(SLUG|AR|FR|EN)\s*===\s*\n(.*?)(?====\s*(?:SLUG|AR|FR|EN)\s*===|\Z)", txt, re.S):
        parts[m.group(1)] = m.group(2).strip()
    return parts


def write_article(item, section, today):
    out = gen(item, section)
    if not out:
        return None
    p = split_parts(out)
    if "AR" not in p or "FR" not in p or "EN" not in p:
        print(f"  ! incomplete output for: {item['title'][:60]}")
        return None
    slug = slugify(p.get("SLUG", item["title"]))
    SEC_AR = {"local": "society", "topic": "activities"}
    for lang, key in (("ar", "AR"), ("fr", "FR"), ("en", "EN")):
        lines = p[key].split("\n", 1)
        title = lines[0].strip().lstrip("#").strip()
        body = lines[1].strip() if len(lines) > 1 else ""
        suffix = "" if lang == "ar" else f".{lang}"
        fm = (f"---\ntitle: {title}\nsection: {SEC_AR.get(section, 'society')}\n"
              f"date: {today}\nauthor: صدى الأرز — متابعة\n"
              f"summary: {body[:140].replace(chr(10),' ')}...\n---\n\n{body}\n")
        (ROOT / "articles" / f"{slug}{suffix}.md").write_text(fm, encoding="utf-8")
    return slug


def main():
    today = date.today().isoformat()
    cutoff = (date.today() - timedelta(days=MAX_AGE_DAYS)).isoformat()
    used = set()
    if USED.exists():
        used = set(USED.read_text(encoding="utf-8").split())

    cands = [r for r in rows()
             if r["date"] >= cutoff and not blocked(r) and r["url"] not in used]
    # freshest + Canadian-flagged sources first
    cands.sort(key=lambda r: r["date"], reverse=True)

    local = pick(cands, LOCAL_KEYS, N_LOCAL)
    remaining = [r for r in cands if r not in local]
    topics = pick(remaining, EVENT_KEYS, N_TOPICS)
    if len(topics) < N_TOPICS:
        topics += [r for r in remaining if r not in topics][: N_TOPICS - len(topics)]

    made = []
    for item, sec in [(i, "local") for i in local] + [(i, "topic") for i in topics]:
        print(f"  drafting: {item['title'][:70]} [{item['source']}]")
        slug = write_article(item, sec, today)
        if slug:
            made.append((slug, item))
            USED.parent.mkdir(exist_ok=True)
            with USED.open("a", encoding="utf-8") as f:
                f.write(item["url"] + "\n")
        time.sleep(5)

    OUT.write_text(
        f"# Auto edition {today}\n\n" + "".join(
            f"- {i['title']} — {i['source']} → articles/{s}.md\n"
            for s, i in made), encoding="utf-8")
    print(f"Generated {len(made)} articles -> articles/")


if __name__ == "__main__":
    main()
