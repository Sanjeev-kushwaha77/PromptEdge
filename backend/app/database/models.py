"""
PromptEdge — Database Models (ORM)

Four tables serving the proposal's architecture:

  Client       — API clients that call the gateway (§5.1 auth)
  User         — dashboard admins / SOC analysts (§6 use cases)
  Policy       — configurable policy rules (§11)
  AuditEvent   — metadata-only record of every decision (§12 privacy)
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def _utcnow() -> datetime:
    """Timezone-aware UTC timestamp helper."""
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Client — API clients (apps) allowed to call /api/chat
# ---------------------------------------------------------------------------

class Client(Base):
    """
    A registered client application (e.g. "hr-portal", "dev-assistant").

    API keys are stored as a hash (never plaintext) — matches proposal
    §5.1 "gateway-issued API keys" and §12 "protect API keys".
    """

    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)

    # Store SHA-256 hash of the API key; raw key shown once on creation
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    # Comma-separated allowed model routes, or "*" for all
    allowed_models: Mapped[str] = mapped_column(String(256), default="*", nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---------------------------------------------------------------------------
# User — dashboard administrators / SOC analysts
# ---------------------------------------------------------------------------

class User(Base):
    """
    A dashboard user (admin or analyst).

    Password is stored as a bcrypt hash — never plaintext (paper §12).
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # "admin" (can manage policies/clients) or "analyst" (read-only dashboard)
    role: Mapped[str] = mapped_column(String(32), default="analyst", nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---------------------------------------------------------------------------
# Policy — configurable security policy rules
# ---------------------------------------------------------------------------

class Policy(Base):
    """
    A configurable security policy rule.

    Examples (paper §11):
      rule_name="block_on_secret", condition="severity == high",
      action="block", enabled=True

    The policy engine currently implements defaults in code; this table
    allows admins to view/override rules via the dashboard (Step 21).
    """

    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    condition: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)  # allow/block/redact/alert
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---------------------------------------------------------------------------
# AuditEvent — metadata-only record of every gateway decision
# ---------------------------------------------------------------------------

class AuditEvent(Base):
    """
    Audit record for one gateway request (prompt-side decision).

    PRIVACY (paper §12): stores NO raw prompt and NO raw response.
    Only metadata: who, when, what action, risk level/score, rules,
    finding count, latency.

    This is the table the dashboard queries to show SOC events.
    """

    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Who + when
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )
    client_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    # FK relation (nullable — client may be unknown/missing during early steps)
    client_pk: Mapped[int | None] = mapped_column(
        ForeignKey("clients.id"), nullable=True
    )

    # What decision
    action: Mapped[str] = mapped_column(String(32), nullable=False)         # allow/block/redact/alert
    reason: Mapped[str] = mapped_column(String(128), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)     # low/medium/high
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    findings_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rules_applied: Mapped[str] = mapped_column(Text, default="", nullable=False)  # comma-joined rule ids
    alert_emitted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Which model / route + timing
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Correlation id (to join prompt-side and response-side events later)
    request_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)

        # Analyst review (Step 22) — nullable until reviewed
    analyst_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    analyst_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ---------------------------------------------------------------------------
# Session — tracks PII types seen across prompts in one chat session
# ---------------------------------------------------------------------------

class Session(Base):
    """
    Tracks distinct PII types seen in a chat session (10-minute window).

    Privacy (paper §12):
    - Stores ONLY PII *types* (e.g. "PII_EMAIL", "PII_PERSON_NAME") as JSON.
    - NEVER stores raw PII values or prompt text.

    Purpose (Step 21B — slow-drip exfiltration defense):
    - A session that accumulates 3+ distinct PII types across multiple
      prompts is treated as an identifying profile -> policy blocks.
    """

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)

    # JSON list of PII rule_ids seen in this session, e.g. ["PII_EMAIL", "PII_PHONE"]
    pii_types: Mapped[str] = mapped_column(Text, default="[]", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True
    )

    # ---------------------------------------------------------------------------
# PolicyException — scoped, expiring false-positive exceptions (Step 22)
# ---------------------------------------------------------------------------

class PolicyException(Base):
    """
    A scoped, expiring allowlist exception created when an analyst marks
    a finding as a false positive.

    Scope:
    - client_id: exception only applies to this client
    - rule_id:   exception only applies to this specific rule (e.g. BLOCK_ON_SECRET)
    - expires_at: exception expires after N days — analyst must re-approve
    - created_by: which admin user created the exception (audit trail)

    Policy engine checks exceptions before deciding (Step 22-2).
    """

    __tablename__ = "policy_exceptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    rule_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ---------------------------------------------------------------------------
# EventEvidence — sanitized evidence per finding (Step 22A — evidence-based)
# ---------------------------------------------------------------------------

class EventEvidence(Base):
    """
    Sanitized evidence record — one per finding per event.

    Privacy (paper §12 + evidence investigation principle):
    - Stores ONLY masked snippet context (40-60 chars, sensitive value masked)
    - NEVER stores full prompt / response / raw matched values
    - NEVER stores tokenization mapping

    Enables analysts to judge true positive vs false positive using
    contextual evidence without storing the full prompt.
    """

    __tablename__ = "event_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    event_id: Mapped[int] = mapped_column(
        ForeignKey("audit_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    detector: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)       # secret / pii / prompt_injection
    rule_id: Mapped[str] = mapped_column(String(128), nullable=False)
    inspection_stage: Mapped[str] = mapped_column(String(32), nullable=False)  # incoming_prompt / ai_response

    masked_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    start_offset: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_offset: Mapped[int | None] = mapped_column(Integer, nullable=True)

    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)