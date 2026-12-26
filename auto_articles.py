#!/usr/bin/env python3
"""
Weekly Sunday edition for sadaalarz.com — v2 (2026-12-16).

Why v2: v1 sent the AI only a Google News headline, so it invented details.
v2 rules (see CLAUDE.md, « Règles de contenu »):
  1. Sources = direct publisher RSS (real URLs). Lebanese outlets + Canadian
     outlets filtered on Lebanon keywords (diaspora angle first).
  2. The FULL source text is fetched (page <p> or RSS description). No text,
     no article.
  3. The AI writes ONLY from that text, never longer than it.
  4. A second AI pass checks every sentence against the source; anything
     unsupported -> rewrite (max 3 attempts), then skip.
  5. No 20-word run copied from the source outside quotations (copyright).
  6. Honest byline « Rédaction » + AI disclosure line + source link.
Max 5 articles/day, max 2 per outlet, near-duplicate topics skipped. Stdlib only.

Usage: python auto_articles.py            # publish into articles/
       python auto_articles.py --dry-run  # write into auto/preview/ only
"""

import os
import re
import sys
import json
import time
import html
import shutil
import datetime
import subprocess
import urllib.request
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLES_DIR = ROOT / "articles"
AUTO_DIR = ROOT / "auto"
USED_TSV = AUTO_DIR / "used.tsv"
MORNING_MD = AUTO_DIR / "morning.md"
PREVIEW_DIR = AUTO_DIR / "preview"

MAX_TOTAL = 5
MAX_PER_SOURCE = 2  # plus too_similar() for topic variety
MAX_AGE_DAYS = 7  # weekly edition: cover the whole week
MIN_SOURCE_CHARS = 300
MAX_SOURCE_CHARS = 7000

MODELS = ["claude-haiku-5-5", "claude-haiku-4-5-20251001"]
API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

# (outlet name, feed url, needs_lebanon_keyword, priority 0=first)
FEEDS = [
    # Canadian outlets — only stories that mention Lebanon (diaspora angle)
    ("CBC News", "https://www.cbc.ca/webfeed/rss/rss-canada-montreal", True, 0),
    ("CBC News", "https://www.cbc.ca/webfeed/rss/rss-canada", True, 0),
    ("CBC News", "https://www.cbc.ca/webfeed/rss/rss-world", True, 0),
    ("Radio-Canada", "https://ici.radio-canada.ca/rss/5717", True, 0),
    ("Radio-Canada", "https://ici.radio-canada.ca/rss/4159", True, 0),
    ("La Presse", "https://www.lapresse.ca/actualites/rss", True, 0),
    ("La Presse", "https://www.lapresse.ca/international/rss", True, 0),
    ("Le Devoir", "https://www.ledevoir.com/rss/section/monde.xml", True, 0),
    # International public / reference outlets — Lebanon pages (neutral)
    ("France 24", "https://www.france24.com/fr/tag/liban/rss", False, 1),
    ("France 24", "https://www.france24.com/en/tag/lebanon/rss", False, 1),
    ("RFI", "https://www.rfi.fr/fr/tag/liban/rss", False, 1),
    ("Le Monde", "https://www.lemonde.fr/liban/rss_full.xml", False, 1),
    ("BBC", "https://feeds.bbci.co.uk/arabic/rss.xml", True, 1),
    ("BBC", "https://feeds.bbci.co.uk/news/world/middle_east/rss.xml", True, 1),
    ("ONU Info", "https://news.un.org/feed/subscribe/fr/news/region/middle-east/feed/rss.xml", True, 1),
    ("ONU Info", "https://news.un.org/feed/subscribe/ar/news/region/middle-east/feed/rss.xml", True, 1),
    ("RFI", "https://www.rfi.fr/fr/moyen-orient/rss", True, 1),
    ("France 24", "https://www.france24.com/ar/%D8%A7%D9%84%D8%B4%D8%B1%D9%82-%D8%A7%D9%84%D8%A3%D9%88%D8%B3%D8%B7/rss", True, 1),
    # Lebanese outlets (non-partisan / official agency). Not used on purpose:
    # outlets tied to a party, camp or foreign state (see BLOCK_RE, CLAUDE.md).
    ("NNA", "https://nna-leb.gov.lb/en/rss", False, 1),
    ("NNA", "https://nna-leb.gov.lb/fr/rss", False, 1),
    ("Beirut Today", "https://beirut-today.com/feed/", False, 1),
    ("Libnanews", "https://libnanews.com/feed/", True, 1),
    ("The961", "https://www.the961.com/feed/", False, 2),
]

LEB_RE = re.compile(r"liban|lebanon|lebanese|libanais|beyrouth|beirut|لبنان|بيروت", re.I)
DIASPORA_RE = re.compile(r"canad|québec|quebec|montr[ée]al|laval|ottawa|toronto|diaspora", re.I)
BLOCK_RE = re.compile(
    r"\bmtv\b|manar|المنار|tayyar|\botv\b|\bnbn\b|al-akhbar|kataeb|الكتائب|"
    r"lebanese forces|القوات اللبنانية|mayadeen|الميادين|isis|daesh|داعش|beheading|porn",
    re.I)
SKIP_RE = re.compile(r"horoscope|weather today|prayer times|lottery|loto", re.I)

AUTHORS = {"ar": "هيئة التحرير", "fr": "Rédaction", "en": "Editorial desk"}
DISCLOSURE = {
    "ar": "أُعِدّ هذا الملخّص بمساعدة الذكاء الاصطناعي انطلاقًا من نص المصدر أدناه، وتمّ التحقق آليًا من أن كل معلومة فيه واردة في المصدر.",
    "fr": "Résumé préparé avec l’aide de l’IA à partir du texte de la source ci-dessous ; chaque information a été vérifiée automatiquement contre ce texte.",
    "en": "Summary prepared with AI assistance from the source text below; every fact was automatically checked against that text.",
}
CREDIT = {"ar": "> المصدر: [{s}]({u})", "fr": "> Source : [{s}]({u})", "en": "> Source: [{s}]({u})"}
SECTIONS = {"politics", "society", "activities", "lebanese-canada", "lebanon"}


def log(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------- fetching
def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "fr,en;q=0.8,ar;q=0.6"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def clean(s):
    s = re.sub(r"<!\[CDATA\[|\]\]>", "", s or "")
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()


def parse_feed(outlet, url, need_kw, prio):
    try:
        xml = http_get(url)
    except Exception as e:
        log(f"  [feed fail] {outlet} {url}: {e}")
        return []
    out = []
    for block in re.findall(r"<item\b.*?</item>", xml, re.S):
        def tag(t):
            m = re.search(rf"<{t}\b[^>]*>(.*?)</{t}>", block, re.S)
            return m.group(1) if m else ""
        title = clean(tag("title"))
        link = clean(tag("link")).split("?utm_")[0]
        desc = clean(tag("content:encoded")) or clean(tag("description"))
        desc = re.sub(r"^Les articles publiés par Libnanews, le média citoyen du Liban\s*", "", desc)
        try:
            date = parsedate_to_datetime(clean(tag("pubDate"))).date()
        except Exception:
            date = None
        if not title or not link:
            continue
        hay = f"{title} {desc[:250]}"  # not the whole desc: feed boilerplate can say "Liban"
        if need_kw and not LEB_RE.search(hay):
            continue
        out.append({"outlet": outlet, "url": link, "title": title, "desc": desc,
                    "date": date, "prio": prio, "diaspora": bool(DIASPORA_RE.search(hay))})
    return out


class ParaParser(HTMLParser):
    SKIP = {"script", "style", "nav", "footer", "header", "aside", "form", "figure", "noscript"}

    def __init__(self):
        super().__init__()
        self.skip = 0
        self.inp = 0
        self.buf = []
        self.paras = []

    def handle_starttag(self, t, a):
        if t in self.SKIP:
            self.skip += 1
        if t == "p":
            self.inp += 1
            self.buf = []

    def handle_endtag(self, t):
        if t in self.SKIP and self.skip:
            self.skip -= 1
        if t == "p" and self.inp:
            self.inp -= 1
            x = re.sub(r"\s+", " ", "".join(self.buf)).strip()
            if len(x) >= 60 and not re.search(r"cookie|abonn|subscribe|newsletter|©", x, re.I):
                self.paras.append(x)

    def handle_data(self, d):
        if self.inp and not self.skip:
            self.buf.append(d)


def source_text(item):
    """Full text of the story: article page paragraphs, else RSS description."""
    text = ""
    try:
        p = ParaParser()
        p.feed(http_get(item["url"]))
        text = "\n".join(dict.fromkeys(p.paras))  # dedupe, keep order
    except Exception as e:
        log(f"    [page fail] {e}")
    if len(text) < MIN_SOURCE_CHARS and len(item["desc"]) > len(text):
        text = item["desc"]
    text = re.sub(r"^NNA\s*-\s*", "", text.strip())
    return text[:MAX_SOURCE_CHARS] if len(text) >= MIN_SOURCE_CHARS else ""


# ---------------------------------------------------------------- selection
def read_used():
    if not USED_TSV.exists():
        return set()
    return {ln.split("\t")[0].strip() for ln in USED_TSV.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()}


# Topic clusters work across languages (titles come in ar/fr/en): max 2 stories per cluster per day.
TOPICS = [re.compile(p, re.I) for p in (
    r"hezbollah|hizbollah|حزب الله",
    r"unifil|finul|يونيفيل|اليونيفيل",
    r"isra[eë]l|إسرائيل",
    r"iran|إيران|عراقجي",
)]


def too_similar(title, chosen, limit=2):
    """Variety: skip a story if `limit` chosen stories share its topic cluster or 2+ key words."""
    key = {w for w in re.findall(r"\w{5,}", title.lower())}
    close = sum(1 for c in chosen if len(key & set(re.findall(r"\w{5,}", c.lower()))) >= 2)
    for t in TOPICS:
        if t.search(title):
            close = max(close, sum(1 for c in chosen if t.search(c)))
    return close >= limit


def norm_title(t):
    return re.sub(r"[^\w ]", "", t.lower())[:70]


def candidates(used):
    today = datetime.date.today()
    items, seen = [], set()
    for outlet, url, need_kw, prio in FEEDS:
        for it in parse_feed(outlet, url, need_kw, prio):
            if it["url"] in used or BLOCK_RE.search(it["title"]) or SKIP_RE.search(it["title"]):
                continue
            if it["date"] and not (-1 <= (today - it["date"]).days <= MAX_AGE_DAYS):  # -1: feeds use UTC
                continue
            k = norm_title(it["title"])
            if k in seen:
                continue
            seen.add(k)
            items.append(it)
    # diaspora stories first, then Canadian outlets, then Lebanese outlets, newest first
    items.sort(key=lambda i: (not i["diaspora"], i["prio"], -(i["date"] or today).toordinal()))
    return items


# ---------------------------------------------------------------- AI
def find_api_key():
    k = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if k:
        return k
    for p in [Path(r"C:\Users\hisha\outils-ventes\.env"),
              ROOT.parent / "career-agent" / "chatbot" / ".env",
              Path(r"C:\hisha-dev\career-agent\chatbot\.env")]:
        try:
            m = re.search(r"^ANTHROPIC_API_KEY\s*=\s*(.+)$", p.read_text(encoding="utf-8", errors="replace"), re.M)
        except OSError:
            continue
        if m:
            return m.group(1).strip().strip("'\"")
    raise RuntimeError("ANTHROPIC_API_KEY not found")


_model_ok = None


def call_ai(api_key, prompt, max_tokens=8000):  # 3 languages; Arabic is token-heavy
    global _model_ok
    models = [_model_ok] if _model_ok else MODELS
    last = ""
    for model in models:
        body = json.dumps({"model": model, "max_tokens": max_tokens,
                           "messages": [{"role": "user", "content": prompt}]})
        # body via stdin: curl.exe on Windows cannot open files under the Arabic folder path
        proc = subprocess.run(
            [shutil.which("curl") or "curl.exe", "-sS", "-X", "POST", API_URL,
             "-H", f"x-api-key: {api_key}", "-H", f"anthropic-version: {ANTHROPIC_VERSION}",
             "-H", "content-type: application/json", "-H", f"User-Agent: {UA}",
             "--data-binary", "@-"],
            input=body, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            last = proc.stdout[:300] or proc.stderr[:300]
            continue
        if data.get("type") == "error":
            last = json.dumps(data)[:300]
            if "model" in last.lower() or "not_found" in last:
                continue  # try the next model
            raise RuntimeError(last)
        _model_ok = model
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
    raise RuntimeError(f"API failed: {last}")


WRITE_PROMPT = """You are a careful news editor for « Sada Al-Arz », an independent, secular, non-partisan newspaper for the Lebanese diaspora in Canada.

Write a short news brief based ONLY on the SOURCE TEXT below. The source text is all the information you have.

STRICT RULES
- Every fact (names, numbers, dates, places, quotes, reactions, causes) must appear in the source text. If it is not in the text, do not write it. No background knowledge, no guesses, no "authorities are investigating" unless the text says so.
- Never longer than the source. 2 to 4 short paragraphs per language; fewer if the source is short.
- Neutral wire-service tone: no adjectives of judgement, no analysis, no prediction, no opinion. If sides disagree, give each side as the text does.
- Use your own words. Never copy more than 8 consecutive words from the source, except a short quote in quotation marks attributed as in the text.
- Do not name the outlet in the body (the source link is added automatically).
- Non-sectarian wording: never describe a person, party or group by religion or sect (no "Shiite militia", "Christian party", "Sunni leader"); use their name and role. No loaded labels ("pro-Iranian", "terrorist", "resistance", "regime") unless inside a quotation attributed as in the text.
- Section: lebanese-canada (Lebanese people or the Lebanese community in Canada), lebanon (news in Lebanon), politics (political decisions or diplomacy about Lebanon), society (social issues, economy, culture, people), activities (community or cultural events).
{feedback}
SOURCE ({outlet}, {url}):
\"\"\"
{text}
\"\"\"

OUTPUT exactly this format, nothing before or after:
===SLUG===
<lowercase-ascii-slug-with-hyphens>
===AR===
title: <Arabic title>
section: <section>
summary: <one Arabic sentence>
---
<Arabic paragraphs>
===FR===
title: <French title>
section: <section>
summary: <one French sentence>
---
<French paragraphs>
===EN===
title: <English title>
section: <section>
summary: <one English sentence>
---
<English paragraphs>
"""

CHECK_PROMPT = """You are a fact-checker. Compare the BRIEF (three languages) with the SOURCE TEXT.
List every sentence of the brief (in any language) that states something NOT supported by the source text: an added fact, number, name, date, cause, reaction, quote or judgement. Paraphrase is fine; the meaning must match.

SOURCE TEXT:
\"\"\"
{text}
\"\"\"

BRIEF:
\"\"\"
{brief}
\"\"\"

Answer with JSON only, no other text: {{"ok": true or false, "unsupported": ["sentence", ...]}}"""


SEC_RE = re.compile(r"^===([A-Z]+)===\s*$", re.M)


def parse(raw):
    marks = list(SEC_RE.finditer(raw))
    parts = {m.group(1): raw[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(raw)].strip()
             for i, m in enumerate(marks)}
    if not {"SLUG", "AR", "FR", "EN"} <= parts.keys():
        raise ValueError("missing sections")
    out = {"slug": re.sub(r"-+", "-", re.sub(r"[^a-z0-9-]+", "-", parts["SLUG"].lower())).strip("-")[:80]}
    if not out["slug"]:
        raise ValueError("empty slug")
    for lang in ("AR", "FR", "EN"):
        bits = re.split(r"\n\s*-{3,}\s*\n", "\n" + parts[lang] + "\n", maxsplit=1)
        if len(bits) != 2:
            raise ValueError(f"{lang}: no ---")
        head, body = bits
        meta = dict((k.strip().lower(), v.strip()) for k, v in
                    (ln.split(":", 1) for ln in head.splitlines() if ":" in ln))
        if not meta.get("title") or meta.get("section") not in SECTIONS or not body.strip():
            raise ValueError(f"{lang}: bad header/section/body")
        out[lang.lower()] = {"title": meta["title"].replace('"', "'"), "section": meta["section"],
                             "summary": meta.get("summary", "").replace('"', "'"), "body": body.strip()}
    for l in ("fr", "en"):
        out[l]["section"] = out["ar"]["section"]  # one section for all languages
    return out


def words(s):
    return re.findall(r"\w+", s.lower())


QUOTE_RE = re.compile(r"«[^»]{0,400}»|“[^”]{0,400}”|\"[^\"]{0,400}\"")


def copied_run(src, txt, n=20):
    """True if n consecutive words of txt (outside quotations) appear in src."""
    txt = QUOTE_RE.sub(" ", txt)
    s = words(src)
    grams = {" ".join(s[i:i + n]) for i in range(len(s) - n + 1)}
    t = words(txt)
    return any(" ".join(t[i:i + n]) in grams for i in range(len(t) - n + 1))


def check(api_key, text, art):
    brief = "\n\n".join(f"[{l.upper()}] {art[l]['title']}\n{art[l]['body']}" for l in ("ar", "fr", "en"))
    raw = call_ai(api_key, CHECK_PROMPT.format(text=text, brief=brief), 2500)
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return False, ["checker gave no JSON"]
    try:
        j = json.loads(m.group(0))
    except json.JSONDecodeError:
        return False, ["checker JSON invalid"]
    bad = [str(x) for x in j.get("unsupported", []) if str(x).strip()]
    return bool(j.get("ok")) and not bad, bad


def make_article(api_key, item, text):
    feedback = ""
    for attempt in (1, 2, 3):
        try:
            art = parse(call_ai(api_key, WRITE_PROMPT.format(
                outlet=item["outlet"], url=item["url"], text=text, feedback=feedback)))
        except ValueError as e:
            log(f"    [attempt {attempt}] format: {e} -> retry")
            feedback = ("\nPREVIOUS ATTEMPT REJECTED: the output format was wrong. Use exactly the markers "
                        "===SLUG=== ===AR=== ===FR=== ===EN===, and in each language block the lines title:, section:, "
                        "summary:, then a line with only --- , then the paragraphs.\n")
            continue
        if any(copied_run(text, art[l]["body"]) for l in ("fr", "en")):
            feedback = ("\nPREVIOUS ATTEMPT REJECTED: it copied long passages from the source. Rephrase every sentence "
                        "with a different structure and your own words; keep only short quotations in « ».\n")
            log(f"    [attempt {attempt}] copied text -> retry")
            continue
        ok, bad = check(api_key, text, art)
        if ok:
            return art
        log(f"    [attempt {attempt}] unsupported: {bad[:3]}")
        feedback = ("\nPREVIOUS ATTEMPT REJECTED. These sentences were not supported by the source; "
                    "remove them and add nothing new:\n- " + "\n- ".join(bad[:10]) + "\n")
    return None


# ---------------------------------------------------------------- writing
def write(dirpath, art, item, date_str):
    for lang, suffix in (("ar", ""), ("fr", ".fr"), ("en", ".en")):
        a = art[lang]
        (dirpath / f"{art['slug']}{suffix}.md").write_text(
            "---\n"
            f"title: \"{a['title']}\"\n"
            f"section: {a['section']}\n"
            f"date: {date_str}\n"
            f"author: {AUTHORS[lang]}\n"
            f"summary: \"{a['summary']}\"\n"
            "---\n\n"
            f"{a['body']}\n\n"
            f"*{DISCLOSURE[lang]}*\n\n"
            + CREDIT[lang].format(s=item["outlet"], u=item["url"]) + "\n",
            encoding="utf-8")


def main():
    dry = "--dry-run" in sys.argv
    log(f"[auto_articles v2] start{' (dry run)' if dry else ''}")
    AUTO_DIR.mkdir(exist_ok=True)
    out_dir = PREVIEW_DIR if dry else ARTICLES_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    api_key = find_api_key()
    items = candidates(read_used())
    log(f"[select] {len(items)} candidates")
    today = datetime.date.today().isoformat()
    done, per_src, audit, chosen_titles = [], {}, [], []
    for it in items:
        if len(done) >= MAX_TOTAL:
            break
        if per_src.get(it["outlet"], 0) >= MAX_PER_SOURCE:
            continue
        if too_similar(it["title"], chosen_titles):
            continue
        log(f"[topic] {it['outlet']}: {it['title'][:80]}")
        text = source_text(it)
        if not text:
            log("    [skip] source text too short or unreadable")
            audit.append(f"- {today} SKIP (no text): {it['url']}")
            continue
        try:
            art = make_article(api_key, it, text)
        except Exception as e:
            log(f"    [fail] {e}")
            audit.append(f"- {today} SKIP (error): {it['url']} - {str(e)[:120]}")
            continue
        if not art:
            audit.append(f"- {today} SKIP (fact-check failed twice): {it['url']}")
            continue
        if (ARTICLES_DIR / f"{art['slug']}.md").exists():
            art["slug"] += "-" + today
        write(out_dir, art, it, today)
        if not dry:
            with USED_TSV.open("a", encoding="utf-8") as f:
                f.write(f"{it['url']}\t{today}\n")
        per_src[it["outlet"]] = per_src.get(it["outlet"], 0) + 1
        chosen_titles.append(it["title"])
        done.append(art["slug"])
        audit.append(f"- {today} OK: {art['slug']} - {it['outlet']} - {it['url']}")
        log(f"    [ok] {art['slug']} ({art['ar']['section']})")
        time.sleep(2)
    if not dry and audit:
        with MORNING_MD.open("a", encoding="utf-8") as f:
            f.write("\n".join(audit) + "\n")
    log(f"[done] {len(done)} article(s): {', '.join(done) or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
