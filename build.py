#!/usr/bin/env python3
"""Build sadaaalarz.com — Arabic newspaper static site. Stdlib only.

Usage: python build.py
Reads articles/*.md (YAML front-matter + Markdown), writes the site to docs/.
"""
import re, sys, html, shutil, time
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
ARTICLES = ROOT / "articles"
OUT = ROOT / "docs"

SECTIONS = {
    "politics": "سياسة",
    "society": "مجتمع",
    "activities": "أنشطة",
    "lebanese-canada": "لبنانيون في كندا",
    "lebanon": "لبنان",
    "opinion": "رأي",
}

SITE_NAME = "صدى الأرز"
TAGLINE = "صوتٌ مستقل للبنانيين في الوطن والمهجر — لا حزبيّ ولا طائفيّ"

# ---------- tiny front-matter + markdown ----------

def parse_frontmatter(text):
    meta, body = {}, text
    if text.startswith("---"):
        end = text.index("\n---", 3)
        for line in text[3:end].strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        body = text[end + 4:].lstrip("\n")
    return meta, body

def md_inline(s):
    s = html.escape(s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1" loading="lazy">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s

def md_to_html(md):
    out, para, inlist = [], [], False
    def flush_para():
        if para:
            out.append("<p>" + md_inline(" ".join(para)) + "</p>")
            para.clear()
    def close_list():
        nonlocal inlist
        if inlist:
            out.append("</ul>")
            inlist = False
    for line in md.splitlines():
        s = line.strip()
        if not s:
            flush_para(); close_list(); continue
        if s.startswith("### "):
            flush_para(); close_list(); out.append(f"<h3>{md_inline(s[4:])}</h3>")
        elif s.startswith("## "):
            flush_para(); close_list(); out.append(f"<h2>{md_inline(s[3:])}</h2>")
        elif s.startswith("# "):
            flush_para(); close_list(); out.append(f"<h2>{md_inline(s[2:])}</h2>")
        elif s.startswith("> "):
            flush_para(); close_list(); out.append(f"<blockquote>{md_inline(s[2:])}</blockquote>")
        elif s.startswith(("- ", "* ")):
            flush_para()
            if not inlist:
                out.append("<ul>"); inlist = True
            out.append(f"<li>{md_inline(s[2:])}</li>")
        elif s == "---":
            flush_para(); close_list(); out.append("<hr>")
        else:
            para.append(s)
    flush_para(); close_list()
    return "\n".join(out)

# ---------- pages ----------

def page(title, content, section=None):
    nav = "".join(
        f'<a href="/{slug}/"{" class=\"active\"" if slug == section else ""}>{name}</a>'
        for slug, name in SECTIONS.items()
    )
    return f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | {SITE_NAME}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Cairo:wght@400;600;700;900&family=Noto+Naskh+Arabic:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='80' font-size='80'>🌲</text></svg>">
</head>
<body>
<div class="topbar"><div class="inner">
  <span>sadaaalarz.com</span>
  <span>{date.today().strftime("%Y-%m-%d")}</span>
</div></div>
<header class="masthead"><div class="inner">
  <h1 class="logo"><a href="/">{SITE_NAME}<span class="dot">.</span></a></h1>
  <p class="tagline">{TAGLINE}</p>
</div></header>
<nav class="sections"><div class="inner">{nav}<a href="/about/">عن الصحيفة</a></div></nav>
<main>
{content}
</main>
<footer>
  <p class="logo-sm">{SITE_NAME}</p>
  <p>{TAGLINE}</p>
  <p class="fine">© {date.today().year} sadaaalarz.com — جميع الحقوق محفوظة</p>
</footer>
</body>
</html>"""

def card(a, lead=False):
    sec = SECTIONS.get(a["section"], a["section"])
    if lead:
        return f"""<article class="card lead">
  <div class="lead-body">
    <a class="sec-tag" href="/{a['section']}/">{sec}</a>
    <h3><a href="/a/{a['slug']}.html">{html.escape(a['title'])}</a></h3>
    <p class="summary">{html.escape(a.get('summary', ''))}</p>
    <p class="meta">{a.get('author', 'صدى الأرز')} — {a.get('date', '')}</p>
  </div>
  <div class="lead-side">الخبر الرئيسي في هذا العدد — تابعوا صدى الأرز لتغطية مستقلة لأخبار اللبنانيين في الوطن والمهجر.</div>
</article>"""
    return f"""<article class="card">
  <a class="sec-tag" href="/{a['section']}/">{sec}</a>
  <h3><a href="/a/{a['slug']}.html">{html.escape(a['title'])}</a></h3>
  <p class="summary">{html.escape(a.get('summary', ''))}</p>
  <p class="meta">{a.get('author', 'صدى الأرز')} — {a.get('date', '')}</p>
</article>"""

def main():
    arts = []
    for f in sorted(ARTICLES.glob("*.md")):
        meta, body = parse_frontmatter(f.read_text(encoding="utf-8"))
        meta["slug"] = f.stem
        meta["body"] = md_to_html(body)
        arts.append(meta)
    arts.sort(key=lambda a: a.get("date", ""), reverse=True)

    for attempt in range(4):  # OneDrive peut verrouiller docs/ quelques secondes
        try:
            if OUT.exists():
                shutil.rmtree(OUT)
            break
        except PermissionError:
            if attempt == 3:
                for f in OUT.rglob("*"):
                    if f.is_file():
                        f.unlink()
            else:
                time.sleep(2)
    OUT.mkdir(exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)
    (OUT / "a").mkdir(exist_ok=True)
    (OUT / "CNAME").write_text("sadaaalarz.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    # front page: latest article as lead + rest as cards
    if arts:
        idx = card(arts[0], lead=True) + '<div class="grid">' + "".join(card(a) for a in arts[1:]) + "</div>"
    else:
        idx = "<p>لا مقالات بعد.</p>"
    (OUT / "index.html").write_text(page("الصفحة الرئيسية", idx), encoding="utf-8")

    # section pages
    for slug, name in SECTIONS.items():
        d = OUT / slug
        d.mkdir(exist_ok=True)
        sel = [a for a in arts if a.get("section") == slug]
        body = f'<h2 class="section-title">{name}</h2>' + (
            '<div class="grid">' + "".join(card(a) for a in sel) + "</div>"
            if sel else "<p>لا مقالات في هذا القسم بعد.</p>")
        (d / "index.html").write_text(page(name, body, section=slug), encoding="utf-8")

    # article pages
    for a in arts:
        sec = SECTIONS.get(a["section"], a["section"])
        body = f"""<article class="article">
  <a class="sec-tag" href="/{a['section']}/">{sec}</a>
  <h1>{html.escape(a['title'])}</h1>
  <p class="meta">{a.get('author', 'صدى الأرز')} — {a.get('date', '')}</p>
  <hr>
{a['body']}
  <p class="back"><a href="/{a['section']}/">→ المزيد في قسم {sec}</a></p>
</article>"""
        (OUT / "a" / f"{a['slug']}.html").write_text(page(a["title"], body), encoding="utf-8")

    # about page
    d = OUT / "about"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page("من نحن", """<article class="article">
<h1>من نحن</h1>
<p><strong>صدى الأرز</strong> صحيفة إلكترونية مستقلّة تُعنى بأخبار اللبنانيين في الوطن والمهجر، وبخاصة الجالية اللبنانية في كندا.</p>
<p>نلتزم بخطّ تحريري لا حزبيّ ولا طائفيّ: ننقل الخبر بمهنية، ونفتح صفحاتنا للنقد البنّاء والرأي الحرّ بعيدًا عن اصطفافات الأحزاب.</p>
<p>للتواصل والمساهمة: <a href="mailto:info@sadaaalarz.com">info@sadaaalarz.com</a></p>
</article>"""), encoding="utf-8")

    shutil.copy(ROOT / "style.css", OUT / "assets" / "style.css")
    print(f"Built {len(arts)} articles -> docs/")

if __name__ == "__main__":
    sys.exit(main())
