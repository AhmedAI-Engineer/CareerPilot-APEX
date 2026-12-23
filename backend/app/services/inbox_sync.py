from __future__ import annotations
import email
import imaplib
import re
from email.header import decode_header
from typing import Dict, List, Tuple
from ..db import db
from ..models import ApplicationRecord, EmailAccountConfig, utc_now_iso

IMAP_HOSTS = {
    "gmail": ("imap.gmail.com", 993),
    "outlook": ("outlook.office365.com", 993),
    "yahoo": ("imap.mail.yahoo.com", 993),
}

APPLIED_RE = re.compile(
    r"(thank\s+you\s+for\s+applying|application\s+(received|submitted|confirmed)|we\s+received\s+your\s+application|thanks\s+for\s+applying)",
    re.IGNORECASE,
)
INTERVIEW_RE = re.compile(
    r"(interview\s+invitation|invite\s+you\s+to\s+(an\s+)?interview|schedule\s+(a|your)\s+(call|interview)|technical\s+assessment|next\s+steps\s+in\s+the\s+hiring)",
    re.IGNORECASE,
)
REJECTED_RE = re.compile(
    r"(unfortunately|not\s+moving\s+forward|decided\s+to\s+pursue\s+other|other\s+candidates|position\s+has\s+been\s+filled|unable\s+to\s+move\s+forward)",
    re.IGNORECASE,
)


def _decode_mime(raw: str) -> str:
    if not raw:
        return ""
    parts = decode_header(raw)
    out = []
    for text, enc in parts:
        if isinstance(text, bytes):
            out.append(text.decode(enc or "utf-8", errors="ignore"))
        else:
            out.append(str(text))
    return " ".join(out).strip()


def _infer_imap_host(cfg: EmailAccountConfig) -> Tuple[str, int]:
    if cfg.provider in IMAP_HOSTS:
        return IMAP_HOSTS[cfg.provider]
    host = (cfg.smtp_host or "").replace("smtp.", "imap.")
    return (host or "imap.gmail.com", 993)


def sync_inbox_confirmations(user_id: str, max_emails: int = 40) -> Dict[str, object]:
    """
    Read-only IMAP inbox scanner:
      - Connects to the user's connected Gmail / Outlook / Yahoo account.
      - Inspects the latest `max_emails` subject + sender headers.
      - Matches against companies in the user's Kanban tracker (or discovers new confirmations).
      - Automatically upgrades Saved/Ready -> Applied, or Applied -> Interview / Rejected!
    """
    cfg = db.get_email_config(user_id)
    if not cfg or not cfg.email_address or not cfg.app_password:
        return {
            "synced": False,
            "updated_count": 0,
            "scanned_count": 0,
            "updates": [],
            "message": "Connect your Gmail or Outlook App Password in '4. Email Outreach' first to enable 1-click Inbox Confirmation Auto-Sync.",
        }

    imap_host, imap_port = _infer_imap_host(cfg)
    apps: List[ApplicationRecord] = db.list_applications(user_id)
    updates: List[dict] = []
    scanned = 0

    try:
        mail = imaplib.IMAP4_SSL(imap_host, imap_port, timeout=15)
        mail.login(cfg.email_address.strip(), cfg.app_password.replace(" ", "").strip())
        mail.select("INBOX", readonly=True)
        status, data = mail.search(None, "ALL")
        if status != "OK" or not data or not data[0]:
            mail.logout()
            return {"synced": True, "updated_count": 0, "scanned_count": 0, "updates": [], "message": "Inbox is empty."}

        ids = data[0].split()[-max_emails:]
        ids.reverse()

        for eid in ids:
            st, msg_data = mail.fetch(eid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if st != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue
            scanned += 1
            msg = email.message_from_bytes(msg_data[0][1])
            subj = _decode_mime(msg.get("Subject", ""))
            sender = _decode_mime(msg.get("From", ""))
            combined = f"{sender} {subj}"

            detected_status = None
            if INTERVIEW_RE.search(subj):
                detected_status = "Interview"
            elif REJECTED_RE.search(subj):
                detected_status = "Rejected"
            elif APPLIED_RE.search(subj):
                detected_status = "Applied"
            if not detected_status:
                continue

            # Match against tracked companies
            low_comb = combined.lower()
            for app_rec in apps:
                co_clean = re.sub(r"[^a-z0-9 ]+", "", app_rec.company.lower()).strip()
                if len(co_clean) < 3:
                    continue
                if co_clean in low_comb or co_clean.split()[0] in low_comb:
                    # Only advance forward cleanly
                    rank = {"Saved": 0, "Ready": 1, "Applied": 2, "Interview": 3, "Offer": 4, "Rejected": 4}
                    if rank.get(detected_status, 0) > rank.get(app_rec.status, 0):
                        old_st = app_rec.status
                        app_rec.status = detected_status  # type: ignore
                        app_rec.notes = (app_rec.notes + f" | Auto-synced from email: '{subj[:60]}'").strip(" |")
                        app_rec.updated_at = utc_now_iso()
                        db.save_application(user_id, app_rec)
                        updates.append(
                            {
                                "company": app_rec.company,
                                "job_title": app_rec.job_title,
                                "from_status": old_st,
                                "to_status": detected_status,
                                "email_subject": subj[:90],
                            }
                        )
                    break

        mail.logout()
        return {
            "synced": True,
            "updated_count": len(updates),
            "scanned_count": scanned,
            "updates": updates,
            "message": f"Scanned {scanned} recent inbox emails and auto-updated {len(updates)} tracked application(s)!",
        }
    except imaplib.IMAP4.error as exc:
        return {
            "synced": False,
            "updated_count": 0,
            "scanned_count": scanned,
            "updates": [],
            "message": f"IMAP login failed ({exc}). Ensure IMAP is enabled in Gmail/Outlook and your App Password is valid.",
        }
    except Exception as exc:
        return {
            "synced": False,
            "updated_count": 0,
            "scanned_count": scanned,
            "updates": [],
            "message": f"Inbox sync error: {exc}",
        }
