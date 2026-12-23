from __future__ import annotations
import asyncio
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import List, Optional, Tuple
from ..db import db
from ..models import CandidateProfile, EmailAccountConfig, OutreachItem, TailoredCV, utc_now_iso
from .pdf_export import render_tailored_cv_pdf

PROVIDER_SMTP_PRESETS = {
    "gmail": ("smtp.gmail.com", 587),
    "outlook": ("smtp.office365.com", 587),
    "yahoo": ("smtp.mail.yahoo.com", 587),
}


def test_smtp_connection(cfg: EmailAccountConfig) -> Tuple[bool, str]:
    if not cfg.email_address or not cfg.app_password:
        return False, "Please enter both your email address and 16-character App Password."
    try:
        with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=12) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(cfg.email_address.strip(), cfg.app_password.replace(" ", "").strip())
        return True, f"Verified! Connected to {cfg.smtp_host} as {cfg.email_address}."
    except smtplib.SMTPAuthenticationError:
        return False, "Authentication failed. Enable 2-Step Verification and generate a 16-character App Password."
    except Exception as exc:
        return False, f"SMTP connection error: {exc}"


def _sent_today_count(items: List[OutreachItem]) -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    return sum(1 for i in items if i.status in ("Sent", "Simulated") and (i.sent_at or "").startswith(today))


def _send_single_smtp(user_id: str, cfg: EmailAccountConfig, item: OutreachItem, profile: Optional[CandidateProfile]) -> None:
    msg = EmailMessage()
    sender_name = cfg.from_name or (profile.full_name if profile else "Applicant")
    msg["From"] = f"{sender_name} <{cfg.email_address.strip()}>"
    msg["To"] = item.recipient_email.strip()
    msg["Reply-To"] = cfg.email_address.strip()
    msg["Subject"] = item.subject
    msg.set_content(item.body)

    if item.tailored_cv_id and profile:
        tcv: Optional[TailoredCV] = db.get_tailored_cv(user_id, item.tailored_cv_id)
        if tcv:
            pdf_bytes = render_tailored_cv_pdf(profile, tcv)
            safe_name = (profile.full_name or "Candidate").replace(" ", "_")
            safe_co = "".join(c for c in item.company if c.isalnum() or c in ("-", "_"))[:28] or "Company"
            msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=f"{safe_name}_CV_{safe_co}.pdf")

    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=18) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(cfg.email_address.strip(), cfg.app_password.replace(" ", "").strip())
        server.send_message(msg)


async def send_approved_batch(
    user_id: str,
    item_ids: List[str],
    profile: Optional[CandidateProfile] = None,
    dry_run: bool = True,
) -> Tuple[List[OutreachItem], List[str]]:
    cfg = db.get_email_config(user_id)
    all_items = db.list_outreach(user_id)
    sent_today = _sent_today_count(all_items)
    daily_cap = cfg.daily_limit if cfg else 25
    delay_sec = cfg.delay_seconds if cfg else 4.0

    processed: List[OutreachItem] = []
    warnings: List[str] = []
    domains_used = set()

    if not dry_run and (not cfg or not cfg.email_address or not cfg.app_password):
        warnings.append("Connect your personal Gmail or Outlook App Password first before turning off Safe Dry-Run.")
        return processed, warnings

    for idx, oid in enumerate(item_ids):
        item = db.get_outreach(user_id, oid)
        if not item:
            continue
        if item.status not in ("Draft", "Approved"):
            warnings.append(f"Skipped {item.company}: already {item.status}.")
            continue
        if not item.recipient_email or "@" not in item.recipient_email:
            warnings.append(f"Skipped {item.company}: no recipient email yet. Click Scan Page or Apply Directly.")
            continue
        if sent_today >= daily_cap:
            warnings.append(f"Daily safety limit reached ({daily_cap}/day).")
            break

        domain = item.recipient_email.split("@")[-1].lower()
        if domain in domains_used:
            warnings.append(f"Anti-spam protection: deferred second email to @{domain} ({item.company}).")
            continue

        follow_up = (datetime.now(timezone.utc) + timedelta(days=6)).date().isoformat()

        if not dry_run and cfg:
            try:
                if idx > 0:
                    await asyncio.sleep(min(delay_sec, 10.0))
                await asyncio.to_thread(_send_single_smtp, user_id, cfg, item, profile)
                item.status = "Sent"
                item.delivery_note = f"Sent live from {cfg.email_address} with tailored ATS PDF CV attached."
            except Exception as exc:
                item.delivery_note = f"SMTP error: {exc}"
                warnings.append(f"Failed sending to {item.company}: {exc}")
                db.save_outreach(user_id, item)
                processed.append(item)
                continue
        else:
            item.status = "Simulated"
            item.delivery_note = "Dry-run simulated safely. Connect your email & uncheck Safe Dry-Run to send live."

        item.sent_at = utc_now_iso()
        item.scheduled_follow_up = follow_up
        db.save_outreach(user_id, item)
        db.increment_usage(user_id, "outreach_used", 1)
        processed.append(item)
        sent_today += 1
        domains_used.add(domain)

    return processed, warnings
