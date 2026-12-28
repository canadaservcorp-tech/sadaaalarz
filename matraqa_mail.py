#!/usr/bin/env python3
"""Fetch emails sent to info@sadaalarz.com and append them to matraqa.md.

Reads canada.servcorp@gmail.com via IMAP (app password in outils-ventes/.env).
Each mail's plain-text body becomes notes under its date's `## YYYY-MM-DD`
block in matraqa.md. Processed Message-IDs are logged in matraqa/processed.txt.
Stdlib only. Run before `python build.py` (run-scan.bat does both at 7:05).

Searches [Gmail]/All Mail (not just INBOX): mail Hicham sends to himself
from the same Gmail never enters INBOX — Gmail dedupes it. Only mail From
an address in MATRAQA_SENDERS (GitHub secret) or in the local, untracked
matraqa/senders.txt is published (the column is Hicham's
voice; reader/official mail to info@ must never leak into it).
"""
import imaplib, os, re, subprocess, sys, email
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).parent
MATRAQA = ROOT / "matraqa.md"
PROCESSED = ROOT / "matraqa" / "processed.txt"
SENDERS = ROOT / "matraqa" / "senders.txt"
ENV = Path(r"C:\Users\hisha\outils-ventes\.env")

IMAP_HOST = "imap.gmail.com"
ACCOUNT = "canada.servcorp@gmail.com"
TARGET = "sadaalarz.com"   # any address on this domain counts

HEADER_BLOCK = (
    "# المطرقة — ملاحظات يومية في سطور عابرة\n"
    "# أضف ملاحظة جديدة في أعلى الملف بهذا الشكل:\n"
    "#\n"
    "# ## 2026-01-15\n"
    "# نص الملاحظة الأولى...\n"
    "# سطر آخر يكملها...\n"
    "#\n"
    "# ثم: python build.py && git add -A && git commit -m \"matraqa\" && git push\n"
    "# أو ببساطة: أرسل بريدًا إلى info@sadaalarz.com وسيُنشر تلقائيًا.\n"
)


def app_password():
    if os.environ.get("GMAIL_APP_PASSWORD"):  # GitHub Actions
        return os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
    for line in ENV.read_text(encoding="utf-8").splitlines():
        m = re.match(r"GMAIL_APP_PASSWORD\s*=\s*(.+)", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    sys.exit("GMAIL_APP_PASSWORD not found in .env")


def body_text(msg):
    """Best-effort plain text of the mail body."""
    text = None
    html_part = None
    for part in msg.walk() if msg.is_multipart() else [msg]:
        ctype = part.get_content_type()
        if part.get_content_disposition() == "attachment":
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        charset = part.get_content_charset() or "utf-8"
        try:
            s = payload.decode(charset, errors="replace")
        except LookupError:
            s = payload.decode("utf-8", errors="replace")
        if ctype == "text/plain" and text is None:
            text = s
        elif ctype == "text/html" and html_part is None:
            html_part = s
    if text is None and html_part is not None:
        text = re.sub(r"(?is)<(script|style).*?</\1>", " ", html_part)
        text = re.sub(r"(?i)<br\s*/?>", "\n", text)
        text = re.sub(r"(?i)</p>", "\n\n", text)
        text = re.sub(r"<[^>]+>", "", text)
        import html as h
        text = h.unescape(text)
    return text or ""


# never publish anything that identifies the writer — ghost-written column
SIG_PATTERNS = re.compile(
    r"(?i)(hicham|hisham|zein|zine|eddine|servcorp|serv[ -]?corp|atelier|sur[ -]?mesure"
    r"|entretien|bouclier|radon|yalla|trouvepro|438[-.\s]?831|514[-.\s]?\d|450[-.\s]?\d"
    r"|www\.|https?://|@(?:gmail|hotmail|outlook|sadaalarz)\b|cordialement|regards|salutations)"
)


def clean_body(text):
    """Strip quoted replies, signatures and mail-app footers."""
    lines, out = text.replace("\r", "").split("\n"), []
    for line in lines:
        s = line.strip()
        if re.match(r"^(On .{0,80}wrote:|Le .{0,80}a écrit|-----+|_{3,})", s):
            break
        if re.match(r"(?i)^(sent from my|envoy[ée] (de|depuis)|get outlook|obtenez outlook)", s):
            break
        if s in ("--", "—", "-"):
            break
        out.append(line.rstrip())
    # drop trailing signature lines that carry names/company/phone/links
    while out and (not out[-1].strip() or SIG_PATTERNS.search(out[-1])):
        out.pop()
    text = "\n".join(out).strip("\n")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def is_target(msg):
    addr = " ".join([
        msg.get("To", ""), msg.get("Cc", ""),
        msg.get("Delivered-To", ""), msg.get("X-Forwarded-To", ""),
        msg.get("X-Original-To", ""),
    ]).lower()
    return TARGET in addr


def allowed_senders():
    """Only mail From these addresses may publish — one per line, substring match."""
    text = os.environ.get("MATRAQA_SENDERS", "")  # GitHub Actions
    if not text.strip():
        if not SENDERS.exists():
            restore_senders()
        text = SENDERS.read_text(encoding="utf-8") if SENDERS.exists() else ""
    found = {l.strip().lower() for l in re.split(r"[\n,;]", text)
             if l.strip() and not l.strip().startswith("#")}
    return found or {ACCOUNT.lower()}


def restore_senders():
    """The list left the public repo; the pull that removed it also deletes the
    PC copy, so bring it back once from local git history."""
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                              encoding="utf-8", check=True).stdout
    try:
        rev = git("log", "-1", "--diff-filter=AM", "--format=%H", "--", "matraqa/senders.txt").strip()
        if rev:
            SENDERS.write_text(git("show", rev + ":matraqa/senders.txt"), encoding="utf-8")
    except (OSError, subprocess.CalledProcessError):
        pass


def is_allowed_sender(msg, senders):
    frm = (msg.get("From") or "").lower()
    return any(s in frm for s in senders)


def insert_entries(md, entries):
    """entries: {date: [body1, body2...]} — append to existing date blocks or create."""
    if not md.strip():
        md = HEADER_BLOCK
    for day, bodies in entries.items():
        body = "\n\n".join(b for b in bodies if b)
        if not body:
            continue
        pat = re.compile(rf"(## {re.escape(day)}\s*\n)", re.M)
        m = pat.search(md)
        if m:
            # insert right after the day's heading, before its existing text
            pos = m.end()
            md = md[:pos] + "\n" + body + "\n" + md[pos:]
        else:
            # new block goes right after the comment header, newest on top
            first = re.search(r"^## \d{4}-\d{2}-\d{2}", md, re.M)
            block = f"## {day}\n\n{body}\n\n"
            md = (md[:first.start()] + block + md[first.start():]
                  if first else md.rstrip() + "\n\n" + block)
    return md


def main():
    pw = app_password()
    processed = set()
    if PROCESSED.exists():
        processed = set(PROCESSED.read_text(encoding="utf-8").split())

    M = imaplib.IMAP4_SSL(IMAP_HOST)
    M.login(ACCOUNT, pw)
    senders = allowed_senders()
    # All Mail catches self-sent mail (Gmail keeps it out of INBOX) and mail
    # already read elsewhere; processed.txt prevents re-publishing.
    M.select('"[Gmail]/All Mail"', readonly=True)
    from datetime import date, timedelta
    since = (date.today() - timedelta(days=30)).strftime("%d-%b-%Y")
    _, data = M.search(None, "TO", TARGET, "SINCE", since)
    entries = {}
    new_ids = []
    for num in data[0].split():
        _, hdr = M.fetch(num, "(BODY.PEEK[HEADER.FIELDS (FROM TO CC DELIVERED-TO X-FORWARDED-TO X-ORIGINAL-TO MESSAGE-ID DATE)])")
        if not hdr or not hdr[0]:
            continue
        msg = email.message_from_bytes(hdr[0][1])
        mid = (msg.get("Message-ID") or f"uid-{num.decode()}").strip()
        if mid in processed or not is_target(msg) or not is_allowed_sender(msg, senders):
            continue
        _, full = M.fetch(num, "(RFC822)")
        fullmsg = email.message_from_bytes(full[0][1])
        try:
            day = parsedate_to_datetime(fullmsg.get("Date")).date().isoformat()
        except Exception:
            day = date.today().isoformat()
        body = clean_body(body_text(fullmsg))
        if not body:
            continue
        entries.setdefault(day, []).append(body)
        new_ids.append(mid)
    M.logout()

    if not new_ids:
        print("No new matraqa mail.")
        return
    MATRAQA.parent.joinpath("matraqa").mkdir(exist_ok=True)
    md = MATRAQA.read_text(encoding="utf-8") if MATRAQA.exists() else ""
    MATRAQA.write_text(insert_entries(md, entries), encoding="utf-8")
    with PROCESSED.open("a", encoding="utf-8") as f:
        for mid in new_ids:
            f.write(mid + "\n")
    print(f"Added {len(new_ids)} mail(s) to matraqa.md")
    sys.exit(42)  # exit code 42 = new mail was added (used by matraqa-poll.bat)


if __name__ == "__main__":
    main()
