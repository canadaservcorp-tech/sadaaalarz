#!/usr/bin/env python3
"""Scan Canadian press for Lebanon / Lebanese-diaspora coverage.

Pulls Google News RSS (en-CA + fr-CA) for a fixed query set, dedups against
press/seen.tsv, and appends NEW candidates to press/inbox.md (newest first —
the daily review queue) + press/seen.tsv (full history, never deleted).

Nothing here is auto-published: an editor moves chosen items into
press/items.tsv (date<TAB>title<TAB>source<TAB>url<TAB>note), and build.py
renders them on /press/ with source attribution — titles+links only, rights
stay with the original outlets.

Stdlib only. Run daily (run-scan.bat calls it after build inputs change).
"""
import re, sys, html, time, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime

ROOT = Path(__file__).parent
PRESS = ROOT / "press"
SEEN = PRESS / "seen.tsv"          # url<TAB>date<TAB>source<TAB>title  (full history)
INBOX = PRESS / "inbox.md"         # rolling review queue

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

QUERIES = [
    # Lebanon + diaspora
    ("en", "Lebanese community Canada"),
    ("en", "Lebanese Montreal"),
    ("en", "Lebanese Canadians"),
    ("en", "Lebanon crisis"),
    ("fr", "Libanais Canada"),
    ("fr", "Liban diaspora"),
    ("fr", "communauté libanaise"),
    ("fr", "Liban Montréal"),
    # Middle East
    ("en", "Middle East"),
    ("fr", "Moyen-Orient"),
    ("fr", "Israël Liban"),
    ("en", "Syria Lebanon Israel"),
    # Quebec + Montreal news
    ("fr", "Québec"),
    ("en", "Quebec news"),
    ("fr", "Montréal"),
    ("en", "Montreal news"),
]

CA_SOURCES = {
    "cbc", "ctv", "global news", "toronto star", "thestar", "montreal gazette",
    "national post", "la presse", "le devoir", "journal de montréal", "journal de quebec",
    "radio-canada", "tva", "lcn", "le soleil", "la tribune", "canadian press",
    "citynews", "globalnews", "macleans", "maclean's", "the globe and mail",
    "globe and mail", "winnipeg free press", "ottawa citizen", "toronto sun",
    "halifax examiner", "le journal de montréal", "ici radio-canada", "noovo",
}


def feed(lang, q):
    hl = "en-CA" if lang == "en" else "fr-CA"
    ceid = "CA:en" if lang == "en" else "CA:fr"
    url = ("https://news.google.com/rss/search?q=" +
           urllib.parse.quote(q) + f"&hl={hl}&gl=CA&ceid={ceid}")
    req = urllib.request.Request(url, headers=UA)
    try:
        return ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    except Exception as e:
        print(f"  ! {q}: {e}")
        return None


def items(root):
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        src = (it.findtext("source") or "").strip()
        pub = it.findtext("pubDate") or ""
        try:
            day = parsedate_to_datetime(pub).date().isoformat()
        except Exception:
            day = ""
        yield title, link, src, day


def main():
    PRESS.mkdir(exist_ok=True)
    seen = set()
    if SEEN.exists():
        for line in SEEN.read_text(encoding="utf-8").splitlines():
            if line.strip():
                seen.add(line.split("\t")[0])

    new = []  # (url, day, source, title, is_ca)
    for lang, q in QUERIES:
        time.sleep(4)  # stay under Google's RSS rate limit
        root = feed(lang, q)
        if root is None:
            continue
        for title, link, src, day in items(root):
            if not link or link in seen:
                continue
            seen.add(link)
            is_ca = any(k in src.lower() for k in CA_SOURCES)
            new.append((link, day, src, title, is_ca))

    if not new:
        print("No new press items.")
        return

    new.sort(key=lambda x: (x[1], x[4]), reverse=True)  # newest first, CA sources on top
    with SEEN.open("a", encoding="utf-8") as f:
        for link, day, src, title, _ in new:
            f.write(f"{link}\t{day}\t{src}\t{title.replace(chr(9),' ')}\n")

    stamp = date.today().isoformat()
    block = [f"\n## {stamp}\n"]
    for link, day, src, title, is_ca in new:
        flag = " 🇨🇦" if is_ca else ""
        block.append(f"- **{title}** — {src}{flag} ({day}) — [link]({link})")
    block = "\n".join(block) + "\n"

    old = INBOX.read_text(encoding="utf-8") if INBOX.exists() else \
        "# من الصحافة الكندية — صندوق المراجعة اليومي\n# انقل المختار إلى items.tsv بالصيغة:\n" \
        "# date<TAB>title<TAB>source<TAB>url<TAB>note\n"
    first = re.search(r"^## ", old, re.M)
    INBOX.write_text(
        old[:first.start()] + block + old[first.start():] if first
        else old.rstrip() + "\n" + block, encoding="utf-8")
    print(f"{len(new)} new press item(s) -> press/inbox.md")


if __name__ == "__main__":
    main()
