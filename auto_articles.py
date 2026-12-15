#!/usr/bin/env python3
"""
Daily edition generator for sadaalarz.com.
Reads press/seen.tsv, selects topics, calls Anthropic API via curl.exe,
writes trilingual markdown articles into articles/.

Selection (per run): 5 local (Quebec/Canada/diaspora) + 2 general/event items.
Blocked sources: MTV, Al Manar, and party-affiliated outlets.
Every article carries a source-credit line; wording is ours.
Tracks used URLs in auto/used.tsv so a story is never covered twice.
Stdlib only.
"""

import os
import re
import sys
import json
import time
import shutil
import subprocess
import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
ARTICLES_DIR = REPO_ROOT / "articles"
PRESS_SEEN = REPO_ROOT / "press" / "seen.tsv"
AUTO_DIR = REPO_ROOT / "auto"
USED_TSV = AUTO_DIR / "used.tsv"
MORNING_MD = AUTO_DIR / "morning.md"

BLOCKLIST_SUBSTRINGS = [
    "mtv", "manar", "المنار", "tayyar", "otv", "nbn",
    "al-akhbar", "al akhbar", "الأخبار", "kataeb", "الكتائب",
    "lebanese forces", "القوات", "sawt beirut", "al mayadeen", "الميادين",
    "new tv", "الجديد",
    "isis", "daesh", "داعش", "beheading", "porn", "nazi", "نازي", "مذبحة",
    "from the gazette archives", "archives de la gazette",
    "retour dans nos archives", "look back at", "years ago",
]

LOCAL_KEYWORDS = [
    "quebec", "montréal", "montreal", "canada", "laval",
    "lebanese", "libanais", "diaspora", "community", "immigrant",
]

MAX_LOCAL = 5
MAX_GENERAL = 2
MAX_TOTAL = MAX_LOCAL + MAX_GENERAL

MODEL = "claude-haiku-4-5-20251001"
API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


def log(msg: str) -> None:
    print(msg, flush=True)


def parse_env_key(env_path: Path):
    try:
        text = env_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"ANTHROPIC_API_KEY\s*=\s*(.+)", text)
    if not m:
        return None
    val = m.group(1).strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        val = val[1:-1]
    val = val.strip()
    return val or None


def find_api_key() -> str:
    env_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if env_key:
        log("[env] API key loaded from ANTHROPIC_API_KEY environment variable")
        return env_key
    # career-agent is a SIBLING repo of sadaaalarz, not a subfolder
    candidates = [
        Path(r"C:\Users\hisha\outils-ventes\.env"),
        REPO_ROOT.parent / "career-agent" / "chatbot" / ".env",
        Path(r"C:\hisha-dev\career-agent\chatbot\.env"),
    ]
    for p in candidates:
        key = parse_env_key(p)
        if key:
            log(f"[env] API key loaded from {p}")
            return key
    raise RuntimeError("ANTHROPIC_API_KEY not found in environment or any known .env path")


def read_seen_tsv() -> list:
    items = []
    if not PRESS_SEEN.exists():
        log(f"[warn] {PRESS_SEEN} not found")
        return items
    with PRESS_SEEN.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\n\r")
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) < 4:
                continue
            url, date_s, source, title = parts[0], parts[1], parts[2], parts[3]
            items.append({
                "url": url.strip(),
                "date": date_s.strip(),
                "source": source.strip(),
                "title": title.strip(),
            })
    return items


def read_used_urls() -> set:
    used = set()
    if USED_TSV.exists():
        with USED_TSV.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                u = line.strip().split("\t")[0]
                if u:
                    used.add(u)
    return used


def is_blocked(item: dict) -> bool:
    haystack = (item["source"] + " " + item["title"]).lower()
    for b in BLOCKLIST_SUBSTRINGS:
        if b.lower() in haystack:
            return True
    return False


def is_local(item: dict) -> bool:
    haystack = item["title"].lower()
    for k in LOCAL_KEYWORDS:
        if k.lower() in haystack:
            return True
    return False


def within_last_days(date_str: str, days: int = 2) -> bool:
    try:
        d = datetime.date.fromisoformat(date_str)
    except ValueError:
        return False
    today = datetime.date.today()
    delta = (today - d).days
    return 0 <= delta <= days


def norm_title(title: str) -> str:
    # drop trailing " - Outlet" source suffix and normalize, so the same
    # story syndicated by several outlets dedups to one topic
    t = re.split(r"\s+-\s+", title)[0]
    return re.sub(r"[^a-z0-9àâçéèêëîïôùûü ]", "", t.lower()).strip()


def select_topics(items: list, used: set) -> list:
    eligible = []
    seen_titles = set()
    for it in items:
        if it["url"] in used:
            continue
        if is_blocked(it):
            continue
        if not within_last_days(it["date"], 2):
            continue
        nt = norm_title(it["title"])
        if nt in seen_titles:
            continue
        seen_titles.add(nt)
        eligible.append(it)

    eligible.sort(key=lambda x: x["date"], reverse=True)

    local = [it for it in eligible if is_local(it)]
    general = [it for it in eligible if not is_local(it)]

    chosen = local[:MAX_LOCAL] + general[:MAX_GENERAL]
    return chosen[:MAX_TOTAL]


BRIEF_TEMPLATE = """You are a wire-service news editor. Write a neutral, factual news brief about the following item.

ITEM:
- Title: {title}
- Source outlet: {source}
- URL: {url}

HARD RULES:
- Only who / what / when / where facts. The event exactly as reported.
- NO evaluative adjectives or adverbs (no "brutal", "shocking", "heroic", "widely", etc.).
- NO analysis, implications, predictions, or opinion.
- Do NOT mention the source outlet anywhere in the title, summary, or opening/middle paragraphs — never start with "According to <source>", "Selon <source>", "بحسب <source>", "<source> published...", or "نشرت <source>...". State the reported subject/facts directly.
- Mention the source outlet ONLY in the last sentence of the final paragraph as a complete sentence (Arabic: «وذكرت <source> هذه التفاصيل.» or «... بحسب ما أفادت به <source>.»; French: «Ces informations ont été rapportées par <source>.»; English: «These details were reported by <source>.»).
- If there is a dispute, state each side dryly without favoring one.
- 4 to 5 short paragraphs per language.
- Produce Arabic, French, and English versions.
- Do NOT add commentary, headlines beyond the title, or extra sections.

OUTPUT FORMAT (exactly, with no extra text before or after):

===SLUG===
<lowercase-ascii-slug-using-hyphens>
===AR===
title: <arabic title>
section: <one of: politics|society|activities|lebanese-canada|lebanon|opinion>
summary: <one line in arabic>
---
<4-5 arabic paragraphs separated by blank lines>
===FR===
title: <french title>
section: <one of: politics|society|activities|lebanese-canada|lebanon|opinion>
summary: <one line in french>
---
<4-5 french paragraphs separated by blank lines>
===EN===
title: <english title>
section: <one of: politics|society|activities|lebanese-canada|lebanon|opinion>
summary: <one line in english>
---
<4-5 english paragraphs separated by blank lines>
"""


def build_brief(item: dict) -> str:
    return BRIEF_TEMPLATE.format(
        title=item["title"],
        source=item["source"],
        url=item["url"],
    )


def call_anthropic(api_key: str, brief: str) -> str:
    body = {
        "model": MODEL,
        "max_tokens": 4000,
        "messages": [{"role": "user", "content": brief}],
    }
    body_json = json.dumps(body)

    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    tmp_body = AUTO_DIR / "_api_body.json"
    tmp_body.write_text(body_json, encoding="utf-8")

    curl_bin = shutil.which("curl") or "curl.exe"
    cmd = [
        curl_bin,
        "-sS",
        "-X", "POST",
        API_URL,
        "-H", f"x-api-key: {api_key}",
        "-H", f"anthropic-version: {ANTHROPIC_VERSION}",
        "-H", "content-type: application/json",
        "-H", f"User-Agent: {USER_AGENT}",
        "--data-binary", f"@{tmp_body}",
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
    finally:
        try:
            tmp_body.unlink()
        except OSError:
            pass

    if proc.returncode != 0:
        raise RuntimeError(f"curl failed rc={proc.returncode}: {proc.stderr[:500]}")
    out = proc.stdout
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        raise RuntimeError(f"Invalid JSON from API: {out[:500]}")
    if "content" not in data or not data["content"]:
        raise RuntimeError(f"API error response: {out[:500]}")
    texts = []
    for block in data["content"]:
        if block.get("type") == "text":
            texts.append(block.get("text", ""))
    if not texts:
        raise RuntimeError(f"No text blocks in API response: {out[:500]}")
    return "\n".join(texts).strip()


SECTION_RE = re.compile(r"^===([A-Z]+)===\s*$", re.MULTILINE)


def parse_sections(raw: str) -> dict:
    matches = list(SECTION_RE.finditer(raw))
    if not matches:
        raise ValueError("No section markers found")
    out = {}
    for i, m in enumerate(matches):
        key = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        out[key] = raw[start:end].strip()
    required = {"SLUG", "AR", "FR", "EN"}
    missing = required - set(out.keys())
    if missing:
        raise ValueError(f"Missing sections: {missing}")
    return out


def parse_lang_block(block: str) -> dict:
    lines = block.splitlines()
    sep_idx = None
    for i, ln in enumerate(lines):
        if ln.strip() == "---":
            sep_idx = i
            break
    if sep_idx is None:
        raise ValueError("No '---' separator in language block")
    header_lines = lines[:sep_idx]
    body_lines = lines[sep_idx + 1:]

    title = section = summary = ""
    for ln in header_lines:
        if ln.lower().startswith("title:"):
            title = ln.split(":", 1)[1].strip()
        elif ln.lower().startswith("section:"):
            section = ln.split(":", 1)[1].strip()
        elif ln.lower().startswith("summary:"):
            summary = ln.split(":", 1)[1].strip()

    if not title or not section:
        raise ValueError("Missing title or section in language block")

    allowed_sections = {
        "politics", "society", "activities",
        "lebanese-canada", "lebanon", "opinion",
    }
    if section not in allowed_sections:
        raise ValueError(f"Invalid section: {section}")
    if section == "opinion":
        raise ValueError("Opinion section not allowed")

    body = "\n".join(body_lines).strip()
    if not body:
        raise ValueError("Empty body")

    return {
        "title": title,
        "section": section,
        "summary": summary,
        "body": body,
    }


def sanitize_slug(slug: str) -> str:
    s = slug.strip().lower()
    s = re.sub(r"[^a-z0-9\-]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    if not s:
        raise ValueError("Empty slug after sanitization")
    return s


AUTHORS = {
    "ar": "صدى الأرز — متابعة",
    "fr": "Sadaa Alarz — Veille",
    "en": "Sadaa Alarz — News Desk",
}
CREDIT = {"ar": "> المصدر: {s}", "fr": "> Source : {s}", "en": "> Source: {s}"}
CREDIT_LINK = {"ar": "> المصدر: [{s}]({u})", "fr": "> Source : [{s}]({u})", "en": "> Source: [{s}]({u})"}


def write_article_file(path: Path, lang_block: dict, date_str: str,
                       source: str, lang: str = "ar", url: str = "") -> None:
    credit_line = (
        CREDIT_LINK[lang].format(s=source, u=url)
        if url else CREDIT[lang].format(s=source)
    )
    fm = (
        "---\n"
        f"title: {lang_block['title']}\n"
        f"section: {lang_block['section']}\n"
        f"date: {date_str}\n"
        f"author: {AUTHORS[lang]}\n"
        f"summary: {lang_block['summary']}\n"
        "---\n\n"
        f"{lang_block['body']}\n\n"
        + credit_line + "\n"
    )
    path.write_text(fm, encoding="utf-8")


def append_used(url: str, date_str: str) -> None:
    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    with USED_TSV.open("a", encoding="utf-8") as f:
        f.write(f"{url}\t{date_str}\n")


def append_morning(line: str) -> None:
    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    with MORNING_MD.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def main() -> int:
    log("[auto_articles] start")
    AUTO_DIR.mkdir(parents=True, exist_ok=True)
    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)

    try:
        api_key = find_api_key()
    except RuntimeError as e:
        log(f"[fatal] {e}")
        return 1

    items = read_seen_tsv()
    log(f"[read] {len(items)} items from seen.tsv")

    used = read_used_urls()
    log(f"[read] {len(used)} already-used URLs")

    topics = select_topics(items, used)
    log(f"[select] {len(topics)} topics chosen")

    if not topics:
        log("[info] no topics to process")
        return 0

    today_str = datetime.date.today().isoformat()
    generated_slugs = []
    audit_lines = []

    for idx, item in enumerate(topics, 1):
        log(f"[topic {idx}/{len(topics)}] {item['title'][:60]}...")
        brief = build_brief(item)
        try:
            raw = call_anthropic(api_key, brief)
        except Exception as e:
            log(f"  [api fail] {e}")
            audit_lines.append(f"- {today_str} SKIP (api): {item['url']} - {e}")
            time.sleep(5)
            continue

        try:
            sections = parse_sections(raw)
            slug = sanitize_slug(sections["SLUG"])
            ar = parse_lang_block(sections["AR"])
            fr = parse_lang_block(sections["FR"])
            en = parse_lang_block(sections["EN"])
        except Exception as e:
            log(f"  [parse fail] {e}")
            audit_lines.append(f"- {today_str} SKIP (parse): {item['url']} - {e}")
            time.sleep(5)
            continue

        try:
            write_article_file(ARTICLES_DIR / f"{slug}.md", ar, today_str, item["source"], "ar", item["url"])
            write_article_file(ARTICLES_DIR / f"{slug}.fr.md", fr, today_str, item["source"], "fr", item["url"])
            write_article_file(ARTICLES_DIR / f"{slug}.en.md", en, today_str, item["source"], "en", item["url"])
        except Exception as e:
            log(f"  [write fail] {e}")
            audit_lines.append(f"- {today_str} SKIP (write): {item['url']} - {e}")
            time.sleep(5)
            continue

        append_used(item["url"], today_str)
        audit_lines.append(f"- {today_str} OK: {slug} - {item['source']} - {item['url']}")
        generated_slugs.append(slug)
        log(f"  [ok] {slug}")
        time.sleep(5)

    for line in audit_lines:
        append_morning(line)

    if generated_slugs:
        log("[done] generated slugs: " + ", ".join(generated_slugs))
    else:
        log("[done] no articles generated")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("[abort] interrupted")
        sys.exit(130)
