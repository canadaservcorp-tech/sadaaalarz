#!/usr/bin/env python3
"""Build sadaalarz.com — Arabic newspaper static site. Stdlib only.

Usage: python build.py
Reads articles/*.md (YAML front-matter + Markdown), writes the site to docs/.
"""
import re, sys, html, shutil, time, sqlite3
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
ARTICLES = ROOT / "articles"
OUT = ROOT / "docs"
JOBS_DB = ROOT.parent / "career-agent" / "data" / "jobs.db"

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

# Cedar-of-Lebanon mark — rounded canopy shelves in a ring (الأرز)
_CEDAR = """<g fill="currentColor">
<path d="M32 9c-5 0-8 3-8 5 2-1 5-1 8-1s6 0 8 1c0-2-3-5-8-5z"/>
<path d="M32 15c-8 0-15 3.5-15 8 4-2 10-2.5 15-2.5s11 .5 15 2.5c0-4.5-7-8-15-8z"/>
<path d="M32 23c-11 0-21 5-21 10 6-2.5 14-3.5 21-3.5s15 1 21 3.5c0-5-10-10-21-10z"/>
<path d="M32 33c-14 0-25 6-25 12 8-3.5 17-4.5 25-4.5s17 1 25 4.5c0-6-11-12-25-12z"/>
<path d="M30 44h4l1 8h-6z"/><path d="M25 52h14l2 3H23z"/>
</g>"""

LOGO_MARK = f"""<svg class="mark" viewBox="0 0 64 64" aria-hidden="true">
<circle cx="32" cy="32" r="29" fill="none" stroke="currentColor" stroke-width="2.5"/>
{_CEDAR}
</svg>"""

FAVICON = """data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><circle cx='32' cy='32' r='29' fill='none' stroke='%23074d3a' stroke-width='4'/><g fill='%23074d3a'><path d='M32 9c-5 0-8 3-8 5 2-1 5-1 8-1s6 0 8 1c0-2-3-5-8-5z'/><path d='M32 15c-8 0-15 3.5-15 8 4-2 10-2.5 15-2.5s11 .5 15 2.5c0-4.5-7-8-15-8z'/><path d='M32 23c-11 0-21 5-21 10 6-2.5 14-3.5 21-3.5s15 1 21 3.5c0-5-10-10-21-10z'/><path d='M32 33c-14 0-25 6-25 12 8-3.5 17-4.5 25-4.5s17 1 25 4.5c0-6-11-12-25-12z'/><path d='M30 44h4l1 8h-6z'/><path d='M25 52h14l2 3H23z'/></g></svg>"""

LIVE_JS = """<script>
(function () {
  function tick() {
    var o = { hour: "2-digit", minute: "2-digit" };
    var mtl = new Intl.DateTimeFormat("ar-LB", Object.assign({ timeZone: "America/Toronto" }, o)).format(new Date());
    var bey = new Intl.DateTimeFormat("ar-LB", Object.assign({ timeZone: "Asia/Beirut" }, o)).format(new Date());
    document.getElementById("clocks").textContent = "مونتريال " + mtl + "  |  بيروت " + bey;
    document.getElementById("ar-date").textContent = new Intl.DateTimeFormat("ar-LB", { weekday: "long", year: "numeric", month: "long", day: "numeric" }).format(new Date());
  }
  tick(); setInterval(tick, 30000);
  var W = {0:"☀️",1:"🌤️",2:"⛅",3:"☁️",45:"🌫️",48:"🌫️",51:"🌦️",53:"🌦️",55:"🌦️",61:"🌧️",63:"🌧️",65:"🌧️",71:"🌨️",73:"🌨️",75:"❄️",77:"❄️",80:"🌦️",81:"🌧️",82:"🌧️",85:"🌨️",86:"🌨️",95:"⛈️",96:"⛈️",99:"⛈️"};
  fetch("https://api.open-meteo.com/v1/forecast?latitude=45.5019&longitude=-73.5674&current=temperature_2m,weather_code&timezone=America%2FToronto")
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var c = d.current;
      document.getElementById("wx").textContent = "مونتريال " + (W[c.weather_code] || "🌡️") + " " + Math.round(c.temperature_2m) + "°";
    })
    .catch(function () { document.getElementById("wx").textContent = ""; });
})();
</script>"""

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
<link rel="icon" href="{FAVICON}">
</head>
<body>
<div class="topbar"><div class="inner">
  <span>sadaalarz.com</span>
  <span id="ar-date">{date.today().strftime("%Y-%m-%d")}</span>
</div></div>
<header class="masthead"><div class="inner">
  <h1 class="brand"><a class="logo" href="/">{LOGO_MARK}<span class="wordmark">{SITE_NAME}<span class="dot">.</span><small class="latin">SADAA ALARZ</small></span></a></h1>
  <p class="tagline">{TAGLINE}</p>
</div></header>
<nav class="sections"><div class="inner">{nav}<a href="/jobs/">وظائف</a><a href="/about/">عن الصحيفة</a></div></nav>
<div class="livebar"><div class="inner">
  <span id="wx">…</span>
  <span id="clocks">…</span>
</div></div>
{LIVE_JS}
<main>
{content}
</main>
<footer>
  <p class="logo-sm">{SITE_NAME}</p>
  <p>{TAGLINE}</p>
  <p class="fine">© {date.today().year} sadaalarz.com — جميع الحقوق محفوظة</p>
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
    <p class="meta">{a.get('author', 'صدى الأرز')} · {a.get('date', '')}</p>
  </div>
  <div class="lead-side">الخبر الرئيسي في هذا العدد — تابعوا صدى الأرز لتغطية مستقلة لأخبار اللبنانيين في الوطن والمهجر.</div>
</article>"""
    return f"""<article class="card">
  <a class="sec-tag" href="/{a['section']}/">{sec}</a>
  <h3><a href="/a/{a['slug']}.html">{html.escape(a['title'])}</a></h3>
  <p class="summary">{html.escape(a.get('summary', ''))}</p>
  <p class="meta">{a.get('author', 'صدى الأرز')} · {a.get('date', '')}</p>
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
    (OUT / "CNAME").write_text("sadaalarz.com\n", encoding="utf-8")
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
  <p class="meta">{a.get('author', 'صدى الأرز')} · {a.get('date', '')}</p>
  <hr>
{a['body']}
  <p class="back"><a href="/{a['section']}/">→ المزيد في قسم {sec}</a></p>
</article>"""
        (OUT / "a" / f"{a['slug']}.html").write_text(page(a["title"], body), encoding="utf-8")

    # jobs page — latest postings from career-agent jobs.db
    jobs = []
    if JOBS_DB.exists():
        db = sqlite3.connect(str(JOBS_DB))
        for r in db.execute(
            "SELECT title, employer, location, url, salary_text, posted "
            "FROM jobs WHERE url != '' ORDER BY first_seen DESC LIMIT 60"
        ):
            jobs.append(r)
        db.close()
    d = OUT / "jobs"
    d.mkdir(exist_ok=True)
    rows = []
    seen = set()
    for title, employer, location, url, salary, posted in jobs:
        k = (title or "").strip().lower() + "|" + (employer or "").strip().lower()
        if k in seen:
            continue
        seen.add(k)
        salary = re.sub(r"\s+", " ", salary or "").replace("Salary", "").strip(" :\t")
        rows.append(f"""<tr>
  <td><a href="{html.escape(url)}" target="_blank" rel="noopener"><strong>{html.escape(title or '')}</strong></a></td>
  <td>{html.escape(employer or '')}</td>
  <td>{html.escape(location or '')}</td>
  <td>{html.escape(salary)}</td>
  <td>{html.escape(posted or '')}</td>
  <td><a class="apply" href="{html.escape(url)}" target="_blank" rel="noopener">قدّم الآن</a></td>
</tr>""")
    jbody = """<article class="article jobs-page">
<h1>وظائف في كندا</h1>
<p class="jobs-note">فرص عمل محدّثة يوميًا — مخصّصة لأبناء الجالية. للتقديم، اضغط على المسمّى الوظيفي أو «قدّم الآن». المصادر: Guichet-Emplois (Job Bank)، البلديات والمؤسسات العامة في كيبيك.</p>
""" + ("<table class='jobs'><tr><th>الوظيفة</th><th>جهة العمل</th><th>المكان</th><th>الراتب</th><th>التاريخ</th><th></th></tr>" + "".join(rows) + "</table>" if rows else "<p>لا وظائف حاليًا — تحديث يومي.</p>") + "</article>"
    (d / "index.html").write_text(page("وظائف في كندا", jbody), encoding="utf-8")

    # about page
    d = OUT / "about"
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page("من نحن", """<article class="article">
<h1>من نحن</h1>
<p><strong>صدى الأرز</strong> صحيفة إلكترونية مستقلّة تُعنى بأخبار اللبنانيين في الوطن والمهجر، وبخاصة الجالية اللبنانية في كندا.</p>
<p>نلتزم بخطّ تحريري لا حزبيّ ولا طائفيّ: ننقل الخبر بمهنية، ونفتح صفحاتنا للنقد البنّاء والرأي الحرّ بعيدًا عن اصطفافات الأحزاب.</p>
<p>للتواصل والمساهمة: <a href="mailto:info@sadaalarz.com">info@sadaalarz.com</a></p>
</article>"""), encoding="utf-8")

    shutil.copy(ROOT / "style.css", OUT / "assets" / "style.css")
    print(f"Built {len(arts)} articles -> docs/")

if __name__ == "__main__":
    sys.exit(main())
