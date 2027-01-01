"""
PromptEdge — Chat API Endpoint

POST /api/chat — the end-to-end gateway endpoint.
Rate limiting is enforced via middleware in main.py (per API key).

Auth: X-API-Key header required (Step 19).
Audit: every decision persists to audit_events (Step 20).
Evidence: masked snippets per finding in event_evidence (Step 22A).
"""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.authentication.dependencies import get_current_client
from app.core.config import settings
from app.database.database import get_db
from app.database.models import Client
from app.logging.audit import record_audit_event
from app.providers.mock_adapter import call_mock_provider
from app.providers.ollama_adapter import call_ollama_provider
from app.security.dlp_engine import inspect_pii
from app.security.evidence import build_evidence_records, record_evidence
from app.security.policy_engine import _try_apply_exception, evaluate_policy
from app.security.prompt_inspection import inspect_prompt
from app.security.redaction import redact_findings
from app.security.response_inspection import inspect_response
from app.security.risk_scoring import calculate_risk
from app.security.session_tracker import update_session_pii
from app.security.tokenization import restore_text, tokenize_text

router = APIRouter(prefix="/api", tags=["chat"])


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)
    model: str | None = Field(default=None, description="target model id")
    session_id: str | None = Field(
        default=None,
        description="optional session id for cross-prompt PII tracking",
    )


class ChatResponse(BaseModel):
    action: str
    response: str | None = None
    findings_count: int = 0
    risk_level: str
    risk_score: float
    alert_emitted: bool
    rules_applied: list[str]
    reason: str
    request_id: str


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    client: Client = Depends(get_current_client),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """Inspect a prompt, apply policy, call the model, inspect the response."""
    request_id = str(uuid.uuid4())
    started_at = time.perf_counter()

    # 1. Run detection engines
    secret_findings = inspect_prompt(request.prompt)
    pii_findings = inspect_pii(request.prompt)
    findings = secret_findings + pii_findings

    # 1b. Session-aware PII aggregation
    session_pii_count = 0
    if request.session_id:
        current_pii_types = [f.rule_id for f in pii_findings]
        session_pii_types = update_session_pii(
            db=db,
            session_id=request.session_id,
            pii_rule_ids=current_pii_types,
        )
        session_pii_count = len(session_pii_types)

    # 2. Risk + policy
    risk = calculate_risk(findings)
    decision = evaluate_policy(findings, risk=risk)
    decision = _try_apply_exception(decision, db=db, client_id=client.client_id)

    # 2b. Session bundle override
    if (
        session_pii_count >= 3
        and decision.action not in ("block",)
        and not any(f.severity == "high" for f in findings)
    ):
        from app.security.policy_engine import PolicyDecision
        decision = PolicyDecision(
            action="block",
            reason="session_pii_bundle_detected",
            rules_applied=["BLOCK_ON_SESSION_PII_BUNDLE"],
            risk=risk,
            findings=findings,
            alert_emitted=True,
        )

    # 3. Block path
    if decision.action == "block":
        latency_ms = (time.perf_counter() - started_at) * 1000
        audit_event = record_audit_event(
            db=db,
            client_id=client.client_id,
            action=decision.action,
            reason=decision.reason,
            risk_level=risk.level,
            risk_score=risk.score,
            findings_count=len(findings),
            rules_applied=decision.rules_applied,
            alert_emitted=decision.alert_emitted,
            model=request.model,
            latency_ms=latency_ms,
            request_id=request_id,
        )
        # Evidence snippets (Step 22A) — masked, per finding
        evidence = build_evidence_records(findings, request.prompt, "incoming_prompt")
        record_evidence(db, audit_event.id, evidence)

        raise HTTPException(
            status_code=403,
            detail={
                "action": decision.action,
                "reason": decision.reason,
                "rules_applied": decision.rules_applied,
                "risk_level": risk.level,
                "risk_score": risk.score,
                "request_id": request_id,
            },
        )

    # 4. Prepare prompt
    token_mapping: dict[str, str] = {}
    if decision.action == "tokenize":
        forwarded, token_mapping = tokenize_text(request.prompt, findings)
    elif decision.action == "redact":
        forwarded = redact_findings(request.prompt, findings)
    else:
        forwarded = request.prompt

    # 5. Provider call
    if settings.ai_provider == "ollama":
        provider_response = call_ollama_provider(forwarded, model=request.model)
    else:
        provider_response = call_mock_provider(forwarded)

    # 5b. Restore tokens
    provider_content_final = provider_response.content
    if token_mapping:
        provider_content_final = restore_text(provider_response.content, token_mapping)

    # 6. Response inspection
    response_findings = inspect_response(provider_content_final)
    if response_findings:
        response_risk = calculate_risk(response_findings)
        response_decision = evaluate_policy(response_findings, risk=response_risk)
        if response_decision.action == "block":
            latency_ms = (time.perf_counter() - started_at) * 1000
            audit_event = record_audit_event(
                db=db,
                client_id=client.client_id,
                action="block",
                reason="response_leak_detected",
                risk_level=response_risk.level,
                risk_score=response_risk.score,
                findings_count=len(response_findings),
                rules_applied=response_decision.rules_applied,
                alert_emitted=response_decision.alert_emitted,
                model=request.model,
                latency_ms=latency_ms,
                request_id=request_id,
            )
            # Evidence from the AI response (not the prompt)
            evidence = build_evidence_records(
                response_findings, provider_content_final, "ai_response"
            )
            record_evidence(db, audit_event.id, evidence)

            raise HTTPException(
                status_code=502,
                detail={
                    "action": "block",
                    "reason": "response_leak_detected",
                    "rules_applied": response_decision.rules_applied,
                    "risk_level": response_risk.level,
                    "findings_count": len(response_findings),
                    "request_id": request_id,
                },
            )

    # 7. Audit for allow/redact/tokenize/alert
    latency_ms = (time.perf_counter() - started_at) * 1000
    audit_event = record_audit_event(
        db=db,
        client_id=client.client_id,
        action=decision.action,
        reason=decision.reason,
        risk_level=risk.level,
        risk_score=risk.score,
        findings_count=len(findings),
        rules_applied=decision.rules_applied,
        alert_emitted=decision.alert_emitted,
        model=request.model,
        latency_ms=latency_ms,
        request_id=request_id,
    )
    # Evidence snippets (Step 22A) — masked, per finding
    if findings:
        evidence = build_evidence_records(findings, request.prompt, "incoming_prompt")
        record_evidence(db, audit_event.id, evidence)

    # 8. Return
    return ChatResponse(
        action=decision.action,
        response=provider_content_final,
        findings_count=len(findings),
        risk_level=risk.level,
        risk_score=risk.score,
        alert_emitted=decision.alert_emitted,
        rules_applied=decision.rules_applied,
        reason=decision.reason,
        request_id=request_id,
    )