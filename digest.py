#!/usr/bin/env python3
"""Send the weekly Sadaa Alarz digest to subscribers.txt via Resend.

Collects articles dated within the last 7 days (all languages — one
trilingual email: ar / fr / en blocks) plus the latest Matraqa entry,
builds an HTML mail, and sends it to every address in subscribers.txt
(Resend batch API, via curl + browser UA — bare requests hit Cloudflare).

Run by the Sunday scheduled task after build.py. Stdlib + curl.exe only.
"""
import json, os, re, shutil, subprocess, sys, html as htmllib
from pathlib import Path
from datetime import date, timedelta

ROOT = Path(__file__).parent
ENV = Path(r"C:\Users\hisha\outils-ventes\.env")
SUBS = ROOT / "subscribers.txt"
ARTICLES = ROOT / "articles"
MATRAQA = ROOT / "matraqa.md"
BASE = "https://sadaalarz.com"
ROOTS = {"ar": "/", "fr": "/fr/", "en": "/en/"}
SENDER = "صدى الأرز <info@sadaalarz.com>"

SECTION_NAMES = {
    "ar": {"politics": "سياسة", "society": "مجتمع", "activities": "أنشطة",
           "lebanese-canada": "لبنانيون في كندا", "lebanon": "لبنان", "opinion": "رأي"},
    "fr": {"politics": "Politique", "society": "Société", "activities": "Activités",
           "lebanese-canada": "Libanais au Canada", "lebanon": "Liban", "opinion": "Opinion"},
    "en": {"politics": "Politics", "society": "Society", "activities": "Events",
           "lebanese-canada": "Lebanese in Canada", "lebanon": "Lebanon", "opinion": "Opinion"},
}
BLOCK_TITLE = {"ar": "مقالات هذا الأسبوع", "fr": "Articles de la semaine", "en": "This week's articles"}


def env_val(key):
    if os.environ.get(key):  # GitHub Actions
        return os.environ[key].strip()
    for line in ENV.read_text(encoding="utf-8").splitlines():
        m = re.match(key + r"\s*=\s*(.+)", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    sys.exit(key + " not found in .env")


def parse_article(f):
    stem, lang = f.stem, "ar"
    for suf in (".fr", ".en"):
        if stem.endswith(suf):
            stem, lang = stem[: -len(suf)], suf[1:]
    meta = {}
    text = f.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.index("\n---", 3)
        for line in text[3:end].strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
    meta["slug"], meta["lang"] = stem, lang
    return meta


def latest_matraqa():
    if not MATRAQA.exists():
        return ""
    m = re.search(r"(?ms)^##\s+\d{4}-\d{2}-\d{2}\s*\n(.*?)(?=^##|\Z)",
                  MATRAQA.read_text(encoding="utf-8"))
    if not m:
        return ""
    lines = [l.strip() for l in m.group(1).splitlines() if l.strip() and not l.startswith("#")]
    return "<br>".join(htmllib.escape(l) for l in lines[:6])


def build_html(week):
    parts = [f"""<html><body dir="rtl" style="font-family:Georgia,serif;max-width:640px;margin:auto;padding:16px;background:#faf7f2">
<div style="text-align:center;border-bottom:3px solid #8f1d22;padding-bottom:10px">
<h1 style="color:#8f1d22;margin:0">صدى الأرز</h1>
<p style="color:#666;font-size:13px;margin:4px">Sadaa Alarz — {BASE}</p>
</div>"""]
    for lang in ("ar", "fr", "en"):
        arts = [a for a in week if a["lang"] == lang]
        if not arts:
            continue
        parts.append(f'<h2 dir="{"rtl" if lang=="ar" else "ltr"}" style="color:#8f1d22;border-bottom:1px solid #ddd;padding-bottom:4px;margin-top:28px">{BLOCK_TITLE[lang]}</h2>')
        for a in arts:
            u = BASE + ROOTS[lang] + "a/" + a["slug"] + ".html"
            sec = SECTION_NAMES[lang].get(a.get("section", ""), "")
            parts.append(
                f'<div dir="{"rtl" if lang=="ar" else "ltr"}" style="margin:14px 0">'
                f'<a href="{u}" style="color:#1a1a1a;font-size:17px;font-weight:bold;text-decoration:none">{htmllib.escape(a.get("title",""))}</a>'
                f'<p style="color:#555;font-size:14px;margin:4px 0">{htmllib.escape(a.get("summary",""))}</p>'
                f'<span style="color:#999;font-size:12px">{sec} · {a.get("date","")}</span></div>')
    m = latest_matraqa()
    if m:
        parts.append(f"""<div dir="rtl" style="background:#fff;border:1px solid #8f1d22;border-radius:8px;padding:14px;margin-top:28px">
<h3 style="color:#8f1d22;margin:0 0 8px">المطرقة <small style="font-weight:normal">بقلم: صدى الأرز</small></h3>
<p style="font-size:15px;line-height:2;margin:0">{m}</p>
<p style="margin:8px 0 0"><a href="{BASE}/matraqa/" style="color:#8f1d22;font-size:13px">كل الملاحظات ←</a></p>
</div>""")
    parts.append(f"""<div style="border-top:1px solid #ddd;margin-top:28px;padding-top:12px;color:#999;font-size:12px;text-align:center">
<p><a href="{BASE}" style="color:#8f1d22">sadaalarz.com</a> · <a href="{BASE}/archive/" style="color:#8f1d22">الأرشيف</a> · <a href="{BASE}/press/" style="color:#8f1d22">الصحافة الكندية</a></p>
<p>لإلغاء الاشتراك: ردّ على هذا البريد بكلمة «إلغاء» · To unsubscribe, reply «unsubscribe»</p>
</div></body></html>""")
    return "".join(parts)


def main():
    if not SUBS.exists():
        print("No subscribers.txt — nothing to send.")
        return
    subs = [l.strip() for l in SUBS.read_text(encoding="utf-8").splitlines() if "@" in l]
    if not subs:
        print("Empty subscriber list — nothing to send.")
        return

    cutoff = (date.today() - timedelta(days=7)).isoformat()
    week = [a for a in (parse_article(f) for f in ARTICLES.glob("*.md"))
            if a.get("date", "") >= cutoff]
    if not week:
        print("No articles this week — skipping digest.")
        return

    body = build_html(sorted(week, key=lambda a: a.get("date", ""), reverse=True))
    subject = f"صدى الأرز — نشرة الأسبوع {date.today().isoformat()}"
    payload = [{"from": SENDER, "to": [s], "subject": subject, "html": body}
               for s in subs]
    p = Path(ROOT / ".digest-payload.json")
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    for chunk in (payload[i:i + 100] for i in range(0, len(payload), 100)):
        p.write_text(json.dumps(chunk, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(
            [shutil.which("curl.exe") or "curl", "-s", "-X", "POST", "https://api.resend.com/emails/batch",
             "-H", "Authorization: Bearer " + env_val("RESEND_API_KEY"),
             "-H", "Content-Type: application/json",
             "-H", "User-Agent: Mozilla/5.0",
             "--data-binary", "@" + str(p)],
            capture_output=True, text=True, timeout=60)
        print(r.stdout[:400])
    p.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
