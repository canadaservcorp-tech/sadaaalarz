#!/usr/bin/env python3
"""Maintain subscribers.txt — the Sadaa Alarz newsletter list.

Two sources, both via IMAP on canada.servcorp@gmail.com (All Mail):
1. FormSubmit notifications for the /subscribe/ form — body has an Email field.
2. Direct mail to *@sadaalarz.com with subscribe/unsubscribe wording in the
   subject — the sender's address is added or removed accordingly.

subscribers.txt and subscribers-processed.txt are gitignored (personal data).
Stdlib only.
"""
import imaplib, os, re, sys, email
from pathlib import Path
from email.utils import parseaddr

ROOT = Path(__file__).parent
LIST = ROOT / "subscribers.txt"
PROCESSED = ROOT / "subscribers-processed.txt"
ENV = Path(r"C:\Users\hisha\outils-ventes\.env")

ACCOUNT = "canada.servcorp@gmail.com"
TARGET = "sadaalarz.com"
SUB_RE = re.compile(r"(?i)(اشتراك|subscribe|newsletter|infolettre|نشرة)")
UNSUB_RE = re.compile(r"(?i)(unsubscribe|إلغاء|désabonn|retirer)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def app_password():
    if os.environ.get("GMAIL_APP_PASSWORD"):  # GitHub Actions
        return os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
    for line in ENV.read_text(encoding="utf-8").splitlines():
        m = re.match(r"GMAIL_APP_PASSWORD\s*=\s*(.+)", line.strip())
        if m:
            return m.group(1).strip().strip('"').strip("'")
    sys.exit("GMAIL_APP_PASSWORD not found in .env")


def text_of(msg):
    for part in msg.walk() if msg.is_multipart() else [msg]:
        if part.get_content_type() == "text/plain":
            p = part.get_payload(decode=True)
            if p:
                return p.decode(part.get_content_charset() or "utf-8", errors="replace")
    return ""


def main():
    processed = set()
    if PROCESSED.exists():
        processed = set(PROCESSED.read_text(encoding="utf-8").split())
    subs = set()
    if LIST.exists():
        subs = {l.strip().lower() for l in
                LIST.read_text(encoding="utf-8").splitlines() if "@" in l}

    M = imaplib.IMAP4_SSL("imap.gmail.com")
    M.login(ACCOUNT, app_password())
    M.select('"[Gmail]/All Mail"', readonly=True)
    from datetime import date, timedelta
    since = (date.today() - timedelta(days=60)).strftime("%d-%b-%Y")
    # formsubmit notifications + any mail to the domain
    candidates = set()
    for crit in (("FROM", "formsubmit.co"), ("TO", TARGET, "SINCE", since)):
        _, d = M.search(None, *crit)
        candidates.update(d[0].split())

    added, removed = [], []
    new_ids = []
    for num in candidates:
        _, hdr = M.fetch(num, "(BODY.PEEK[HEADER.FIELDS (FROM TO SUBJECT MESSAGE-ID)])")
        if not hdr or not hdr[0]:
            continue
        msg = email.message_from_bytes(hdr[0][1])
        mid = (msg.get("Message-ID") or "").strip()
        if not mid or mid in processed:
            continue
        subj = msg.get("Subject", "")
        sender = parseaddr(msg.get("From", ""))[1].lower()
        if "formsubmit.co" in (msg.get("From", "") + msg.get("Sender", "")).lower():
            _, full = M.fetch(num, "(RFC822)")
            body = text_of(email.message_from_bytes(full[0][1]))
            m = re.search(r"(?im)^\s*email\s*[:：]\s*(\S+@\S+)", body)
            addr = m.group(1).lower().strip(".,;<>") if m else None
            if addr and addr not in subs:
                subs.add(addr); added.append(addr)
            if addr:
                new_ids.append(mid)
            continue
        if TARGET not in (msg.get("To", "") + msg.get("Delivered-To", "")).lower():
            continue
        if not sender:
            continue
        if UNSUB_RE.search(subj):
            if sender in subs:
                subs.discard(sender); removed.append(sender)
            new_ids.append(mid)
        elif SUB_RE.search(subj):
            if sender not in subs:
                subs.add(sender); added.append(sender)
            new_ids.append(mid)
    M.logout()

    if added or removed:
        LIST.write_text("\n".join(sorted(subs)) + "\n", encoding="utf-8")
    if new_ids:
        with PROCESSED.open("a", encoding="utf-8") as f:
            for mid in new_ids:
                f.write(mid + "\n")
    print(f"subscribers: {len(subs)} total | +{len(added)} / -{len(removed)}"
          + (f" | added: {added}" if added else "")
          + (f" | removed: {removed}" if removed else ""))


if __name__ == "__main__":
    main()
