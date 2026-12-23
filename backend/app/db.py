from __future__ import annotations
import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from typing import Dict, List, Optional
from .auth import hash_password, verify_password
from .config import settings
from .models import (
    AgentTrace,
    ApplicationRecord,
    CandidateProfile,
    EmailAccountConfig,
    EmailAccountPublicStatus,
    IntegrationKeysInput,
    IntegrationKeysStatus,
    NetworkContact,
    OutreachItem,
    PlanTier,
    SavedAnswer,
    TailoredCV,
    UsageStatus,
    UserPublic,
    utc_now_iso,
)

PLAN_SPECS: Dict[PlanTier, dict] = {
    "free": {
        "label": "Free Forever (All Features)",
        "price": "$0 / forever",
        "hunts": 99999,
        "tailors": 99999,
        "outreach": 99999,
        "features": [
            "100% Free for Every Job Seeker Worldwide",
            "16+ Verified Job Sources, 6 Direct ATS & Company Website Scanner",
            "Unlimited Zero-Fabrication CV Tailoring, ATS PDF & Interview Coach",
            "Chrome Autofill Extension, IMAP Inbox Auto-Sync, Q&A Bank & CRM",
        ],
    },
    "pro": {
        "label": "Community Supporter",
        "price": "$0 / forever",
        "hunts": 99999,
        "tailors": 99999,
        "outreach": 99999,
        "features": [
            "All CareerPilot features unlocked free for everyone",
        ],
    },
    "enterprise": {
        "label": "University / Campus Edition",
        "price": "$0 / self-hosted",
        "hunts": 99999,
        "tailors": 99999,
        "outreach": 99999,
        "features": [
            "Unlimited multi-tenant workspaces for 1,000+ students & job seekers",
        ],
    },
}


def _db_path() -> Path:
    p = Path(settings.database_path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parents[1] / p
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


class Database:
    def __init__(self, path: Optional[Path] = None):
        self.path = path or _db_path()
        self._init_schema()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.execute("PRAGMA wal_autocheckpoint=1000;")
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                '''
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    full_name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    is_guest INTEGER NOT NULL DEFAULT 0,
                    plan TEXT NOT NULL DEFAULT 'free',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS profiles (
                    user_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tailored_cvs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tailored_user ON tailored_cvs(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS applications (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_apps_user ON applications(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS outreach_queue (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_outreach_user ON outreach_queue(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS email_config (
                    user_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS integration_keys (
                    user_id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS usage_counters (
                    user_id TEXT PRIMARY KEY,
                    hunts_used INTEGER NOT NULL DEFAULT 0,
                    tailors_used INTEGER NOT NULL DEFAULT 0,
                    outreach_used INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS traces (
                    trace_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    pipeline TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_traces_user ON traces(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS saved_answers (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_qa_user ON saved_answers(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS network_contacts (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_contacts_user ON network_contacts(user_id, updated_at DESC);
                '''
            )

    # --- Users & SaaS Plans ---
    def create_guest_user(self) -> UserPublic:
        uid = f"usr_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO users (id, email, full_name, password_hash, is_guest, plan, created_at) VALUES (?, NULL, ?, '', 1, 'free', ?)",
                (uid, "Guest Workspace", now),
            )
        return UserPublic(id=uid, email="", full_name="Guest Workspace", is_guest=True, plan="free", created_at=now)

    def register_user(self, full_name: str, email: str, password: str, upgrade_guest_id: Optional[str] = None) -> UserPublic:
        norm_email = email.strip().lower()
        pw_hash = hash_password(password)
        now = utc_now_iso()
        with self._conn() as conn:
            if conn.execute("SELECT id FROM users WHERE email = ?", (norm_email,)).fetchone():
                raise ValueError("An account with this email already exists. Please sign in instead.")
            if upgrade_guest_id:
                guest = conn.execute("SELECT id, is_guest, plan FROM users WHERE id = ?", (upgrade_guest_id,)).fetchone()
                if guest and guest["is_guest"] == 1:
                    conn.execute(
                        "UPDATE users SET email = ?, full_name = ?, password_hash = ?, is_guest = 0 WHERE id = ?",
                        (norm_email, full_name.strip(), pw_hash, upgrade_guest_id),
                    )
                    return UserPublic(
                        id=upgrade_guest_id,
                        email=norm_email,
                        full_name=full_name.strip(),
                        is_guest=False,
                        plan=guest["plan"] or "free",
                        created_at=now,
                    )
            uid = f"usr_{uuid.uuid4().hex[:12]}"
            conn.execute(
                "INSERT INTO users (id, email, full_name, password_hash, is_guest, plan, created_at) VALUES (?, ?, ?, ?, 0, 'free', ?)",
                (uid, norm_email, full_name.strip(), pw_hash, now),
            )
        return UserPublic(id=uid, email=norm_email, full_name=full_name.strip(), is_guest=False, plan="free", created_at=now)

    def authenticate_user(self, email: str, password: str) -> Optional[UserPublic]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            return None
        return UserPublic(
            id=row["id"],
            email=row["email"] or "",
            full_name=row["full_name"],
            is_guest=bool(row["is_guest"]),
            plan=row["plan"] or "free",
            created_at=row["created_at"],
        )

    def get_user(self, user_id: str) -> Optional[UserPublic]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        return UserPublic(
            id=row["id"],
            email=row["email"] or "",
            full_name=row["full_name"],
            is_guest=bool(row["is_guest"]),
            plan=row["plan"] or "free",
            created_at=row["created_at"],
        )

    def set_user_plan(self, user_id: str, plan: PlanTier) -> UserPublic:
        with self._conn() as conn:
            row = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                conn.execute(
                    "INSERT INTO users (id, email, full_name, password_hash, is_guest, plan, created_at) VALUES (?, NULL, ?, '', 1, ?, ?)",
                    (user_id, "Workspace User", plan, utc_now_iso()),
                )
            else:
                conn.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, user_id))
        return self.get_user(user_id) or UserPublic(id=user_id, plan=plan)

    def count_users(self) -> int:
        with self._conn() as conn:
            row = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()
        return int(row["c"]) if row else 0

    # --- SaaS Usage Metering ---
    def increment_usage(self, user_id: str, field: str, delta: int = 1) -> None:
        if field not in ("hunts_used", "tailors_used", "outreach_used"):
            return
        now = utc_now_iso()
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO usage_counters (user_id, hunts_used, tailors_used, outreach_used, updated_at) VALUES (?, 0, 0, 0, ?)",
                (user_id, now),
            )
            conn.execute(f"UPDATE usage_counters SET {field} = {field} + ?, updated_at = ? WHERE user_id = ?", (delta, now, user_id))

    def get_usage_status(self, user_id: str) -> UsageStatus:
        user = self.get_user(user_id)
        plan: PlanTier = (user.plan if user else "free")  # type: ignore
        spec = PLAN_SPECS.get(plan, PLAN_SPECS["free"])
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM usage_counters WHERE user_id = ?", (user_id,)).fetchone()
        return UsageStatus(
            plan=plan,
            plan_label=spec["label"],
            price_monthly=spec["price"],
            hunts_used=int(row["hunts_used"]) if row else 0,
            hunts_limit=spec["hunts"],
            tailors_used=int(row["tailors_used"]) if row else 0,
            tailors_limit=spec["tailors"],
            outreach_used=int(row["outreach_used"]) if row else 0,
            outreach_limit=spec["outreach"],
            features=spec["features"],
        )

    # --- Per-User Integration Keys (Job APIs + 8 AI/LLM Providers: Gemini, Groq, DeepSeek, Grok, OpenRouter, Cerebras, HuggingFace, Ollama) ---
    def save_integration_keys(self, user_id: str, incoming: IntegrationKeysInput) -> IntegrationKeysStatus:
        current = self.get_integration_keys_raw(user_id)
        for k, v in incoming.model_dump(exclude_none=True).items():
            clean = str(v).strip()
            if clean == "__CLEAR__":
                current.pop(k, None)
            elif clean:
                current[k] = clean
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO integration_keys (user_id, payload, updated_at) VALUES (?, ?, ?)",
                (user_id, json.dumps(current), utc_now_iso()),
            )
        return self.get_integration_status(user_id)

    def get_integration_keys_raw(self, user_id: str) -> Dict[str, str]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM integration_keys WHERE user_id = ?", (user_id,)).fetchone()
        stored = json.loads(row["payload"]) if row else {}
        merged = {
            "jsearch_rapidapi_key": stored.get("jsearch_rapidapi_key") or settings.jsearch_rapidapi_key,
            "serpapi_key": stored.get("serpapi_key") or settings.serpapi_key,
            "jooble_api_key": stored.get("jooble_api_key") or settings.jooble_api_key,
            "adzuna_app_id": stored.get("adzuna_app_id") or settings.adzuna_app_id,
            "adzuna_app_key": stored.get("adzuna_app_key") or settings.adzuna_app_key,
            "himalayas_api_key": stored.get("himalayas_api_key") or settings.himalayas_api_key,
            "findwork_api_key": stored.get("findwork_api_key") or settings.findwork_api_key,
            "gemini_api_key": stored.get("gemini_api_key") or settings.gemini_api_key,
            "groq_api_key": stored.get("groq_api_key") or settings.groq_api_key,
            "deepseek_api_key": stored.get("deepseek_api_key") or settings.deepseek_api_key,
            "xai_grok_api_key": stored.get("xai_grok_api_key") or settings.xai_grok_api_key,
            "openrouter_api_key": stored.get("openrouter_api_key") or settings.openrouter_api_key,
            "huggingface_api_key": stored.get("huggingface_api_key") or settings.huggingface_api_key,
            "cerebras_api_key": stored.get("cerebras_api_key") or settings.cerebras_api_key,
            "preferred_llm": stored.get("preferred_llm") or settings.llm_provider or "auto",
            "ollama_model": stored.get("ollama_model") or settings.ollama_model,
        }
        return {k: v for k, v in merged.items() if v}

    def get_integration_status(self, user_id: str) -> IntegrationKeysStatus:
        k = self.get_integration_keys_raw(user_id)
        llm_flags = [
            bool(k.get("gemini_api_key")),
            bool(k.get("groq_api_key")),
            bool(k.get("deepseek_api_key")),
            bool(k.get("xai_grok_api_key")),
            bool(k.get("openrouter_api_key")),
            bool(k.get("huggingface_api_key")),
            bool(k.get("cerebras_api_key")),
        ]
        return IntegrationKeysStatus(
            jsearch_connected=bool(k.get("jsearch_rapidapi_key")),
            serpapi_connected=bool(k.get("serpapi_key")),
            jooble_connected=bool(k.get("jooble_api_key")),
            adzuna_connected=bool(k.get("adzuna_app_id") and k.get("adzuna_app_key")),
            himalayas_connected=bool(k.get("himalayas_api_key")),
            findwork_connected=bool(k.get("findwork_api_key")),
            gemini_connected=bool(k.get("gemini_api_key")),
            groq_connected=bool(k.get("groq_api_key")),
            deepseek_connected=bool(k.get("deepseek_api_key")),
            xai_grok_connected=bool(k.get("xai_grok_api_key")),
            openrouter_connected=bool(k.get("openrouter_api_key")),
            huggingface_connected=bool(k.get("huggingface_api_key")),
            cerebras_connected=bool(k.get("cerebras_api_key")),
            preferred_llm=k.get("preferred_llm", "auto"),
            active_llm_Count=sum(1 for f in llm_flags if f),
        )

    # --- Profiles ---
    def save_profile(self, user_id: str, profile: CandidateProfile) -> CandidateProfile:
        profile.id = user_id
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO profiles (user_id, payload, updated_at) VALUES (?, ?, ?)",
                (user_id, profile.model_dump_json(), profile.updated_at),
            )
        return profile

    def get_profile(self, user_id: str) -> Optional[CandidateProfile]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
        return CandidateProfile.model_validate_json(row["payload"]) if row else None

    # --- Tailored CVs ---
    def save_tailored_cv(self, user_id: str, cv: TailoredCV) -> TailoredCV:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO tailored_cvs (id, user_id, job_id, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (cv.id, user_id, cv.job_id, cv.model_dump_json(), cv.created_at),
            )
        return cv

    def get_tailored_cv(self, user_id: str, cv_id: str) -> Optional[TailoredCV]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM tailored_cvs WHERE id = ? AND user_id = ?", (cv_id, user_id)).fetchone()
        return TailoredCV.model_validate_json(row["payload"]) if row else None

    def list_tailored_cvs(self, user_id: str) -> List[TailoredCV]:
        with self._conn() as conn:
            rows = conn.execute("SELECT payload FROM tailored_cvs WHERE user_id = ? ORDER BY created_at DESC LIMIT 80", (user_id,)).fetchall()
        return [TailoredCV.model_validate_json(r["payload"]) for r in rows]

    # --- Applications ---
    def save_application(self, user_id: str, app_rec: ApplicationRecord) -> ApplicationRecord:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO applications (id, user_id, job_id, status, payload, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (app_rec.id, user_id, app_rec.job_id, app_rec.status, app_rec.model_dump_json(), app_rec.updated_at),
            )
        return app_rec

    def list_applications(self, user_id: str) -> List[ApplicationRecord]:
        with self._conn() as conn:
            rows = conn.execute("SELECT payload FROM applications WHERE user_id = ? ORDER BY updated_at DESC", (user_id,)).fetchall()
        return [ApplicationRecord.model_validate_json(r["payload"]) for r in rows]

    def get_application(self, user_id: str, app_id: str) -> Optional[ApplicationRecord]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM applications WHERE id = ? AND user_id = ?", (app_id, user_id)).fetchone()
        return ApplicationRecord.model_validate_json(row["payload"]) if row else None

    def delete_application(self, user_id: str, app_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, user_id))
        return cur.rowcount > 0

    # --- Outreach Queue ---
    def save_outreach(self, user_id: str, item: OutreachItem) -> OutreachItem:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO outreach_queue (id, user_id, status, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (item.id, user_id, item.status, item.model_dump_json(), item.created_at),
            )
        return item

    def list_outreach(self, user_id: str) -> List[OutreachItem]:
        with self._conn() as conn:
            rows = conn.execute("SELECT payload FROM outreach_queue WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
        return [OutreachItem.model_validate_json(r["payload"]) for r in rows]

    def get_outreach(self, user_id: str, item_id: str) -> Optional[OutreachItem]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM outreach_queue WHERE id = ? AND user_id = ?", (item_id, user_id)).fetchone()
        return OutreachItem.model_validate_json(row["payload"]) if row else None

    def delete_outreach(self, user_id: str, item_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM outreach_queue WHERE id = ? AND user_id = ?", (item_id, user_id))
        return cur.rowcount > 0

    # --- Email Config ---
    def save_email_config(self, user_id: str, cfg: EmailAccountConfig) -> EmailAccountConfig:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO email_config (user_id, payload, updated_at) VALUES (?, ?, ?)",
                (user_id, cfg.model_dump_json(), cfg.updated_at),
            )
        return cfg

    def get_email_config(self, user_id: str) -> Optional[EmailAccountConfig]:
        with self._conn() as conn:
            row = conn.execute("SELECT payload FROM email_config WHERE user_id = ?", (user_id,)).fetchone()
        return EmailAccountConfig.model_validate_json(row["payload"]) if row else None

    def get_email_public_status(self, user_id: str) -> EmailAccountPublicStatus:
        cfg = self.get_email_config(user_id)
        if not cfg or not cfg.email_address:
            return EmailAccountPublicStatus(connected=False)
        return EmailAccountPublicStatus(
            connected=bool(cfg.email_address and cfg.app_password),
            provider=cfg.provider,
            smtp_host=cfg.smtp_host,
            smtp_port=cfg.smtp_port,
            email_address=cfg.email_address,
            from_name=cfg.from_name,
            daily_limit=cfg.daily_limit,
            delay_seconds=cfg.delay_seconds,
            verified=cfg.verified,
            has_password=bool(cfg.app_password),
        )

    def clear_email_config(self, user_id: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM email_config WHERE user_id = ?", (user_id,))

    # --- Traces & Privacy ---
    def save_trace(self, user_id: str, trace: AgentTrace) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO traces (trace_id, user_id, pipeline, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                (trace.trace_id, user_id, trace.pipeline, trace.model_dump_json(), trace.created_at),
            )

    def list_traces(self, user_id: str, limit: int = 30) -> List[AgentTrace]:
        with self._conn() as conn:
            rows = conn.execute("SELECT payload FROM traces WHERE user_id = ? ORDER BY created_at DESC LIMIT ?", (user_id, limit)).fetchall()
        return [AgentTrace.model_validate_json(r["payload"]) for r in rows]

    def export_user_data(self, user_id: str) -> dict:
        user = self.get_user(user_id)
        profile = self.get_profile(user_id)
        return {
            "account": user.model_dump() if user else None,
            "usage": self.get_usage_status(user_id).model_dump(),
            "profile": profile.model_dump() if profile else None,
            "email_account": self.get_email_public_status(user_id).model_dump(),
            "applications": [a.model_dump() for a in self.list_applications(user_id)],
            "tailored_cvs": [c.model_dump() for c in self.list_tailored_cvs(user_id)],
            "outreach_queue": [o.model_dump() for o in self.list_outreach(user_id)],
            "traces": [t.model_dump() for t in self.list_traces(user_id, 50)],
        }

    def wipe_user_data(self, user_id: str) -> None:
        with self._conn() as conn:
            for tbl in ["profiles", "tailored_cvs", "applications", "outreach_queue", "traces", "email_config", "integration_keys", "usage_counters", "saved_answers", "network_contacts"]:
                conn.execute(f"DELETE FROM {tbl} WHERE user_id = ?", (user_id,))


    # --- Change Password ---
    def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        with self._conn() as conn:
            row = conn.execute("SELECT password_hash, is_guest FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row or row["is_guest"] == 1:
                return False
            if not verify_password(current_password, row["password_hash"]):
                return False
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user_id))
            return True

    # --- Saved Application Q&A Bank (Simplify / Glever style) ---
    def save_qa(self, user_id: str, qa: SavedAnswer) -> SavedAnswer:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO saved_answers (id, user_id, payload, updated_at) VALUES (?, ?, ?, ?)",
                (qa.id, user_id, qa.model_dump_json(), qa.updated_at),
            )
        return qa

    def list_qa(self, user_id: str) -> List[SavedAnswer]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT payload FROM saved_answers WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            ).fetchall()
        return [SavedAnswer.model_validate_json(r["payload"]) for r in rows]

    def delete_qa(self, user_id: str, qa_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM saved_answers WHERE id = ? AND user_id = ?", (qa_id, user_id))
        return cur.rowcount > 0

    # --- Networking & Recruiter Contacts CRM (Teal / Huntr style) ---
    def save_contact(self, user_id: str, contact: NetworkContact) -> NetworkContact:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO network_contacts (id, user_id, payload, updated_at) VALUES (?, ?, ?, ?)",
                (contact.id, user_id, contact.model_dump_json(), contact.updated_at),
            )
        return contact

    def list_contacts(self, user_id: str) -> List[NetworkContact]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT payload FROM network_contacts WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            ).fetchall()
        return [NetworkContact.model_validate_json(r["payload"]) for r in rows]

    def get_contact(self, user_id: str, contact_id: str) -> Optional[NetworkContact]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT payload FROM network_contacts WHERE id = ? AND user_id = ?",
                (contact_id, user_id),
            ).fetchone()
        return NetworkContact.model_validate_json(row["payload"]) if row else None

    def delete_contact(self, user_id: str, contact_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM network_contacts WHERE id = ? AND user_id = ?", (contact_id, user_id))
        return cur.rowcount > 0


db = Database()
