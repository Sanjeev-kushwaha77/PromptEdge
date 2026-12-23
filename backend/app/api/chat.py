"""
PromptEdge — Chat API Endpoint

POST /api/chat — the first real end-to-end gateway endpoint.

Pipeline:
    prompt
      -> prompt_inspection (secret detection)
      -> dlp_engine (PII detection)
      -> risk_scoring (aggregate)
      -> policy_engine (allow / block / redact / alert)
      -> action:
           allow  -> forward to provider -> return response
           redact -> redact spans, forward to provider -> return response
           block  -> return 403 with decision details
           alert  -> (currently: allow + flag; future prompt-injection)

This is intentionally synchronous and simple. Auth, audit logging,
database persistence, and response inspection come in later steps.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.providers.mock_adapter import call_mock_provider
from app.security.dlp_engine import inspect_pii
from app.security.policy_engine import evaluate_policy
from app.security.prompt_inspection import inspect_prompt
from app.security.redaction import redact_findings
from app.security.risk_scoring import calculate_risk

router = APIRouter(prefix="/api", tags=["chat"])


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)
    model: str = Field(default="mock-echo-1", description="target model id")


class ChatResponse(BaseModel):
    action: str
    response: str | None = None
    findings_count: int = 0
    risk_level: str
    risk_score: float
    alert_emitted: bool
    rules_applied: list[str]
    reason: str


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    Inspect a prompt, apply policy, and (if allowed/redacted) call the model.

    Response action:
      - "allow"  -> prompt was safe, AI response returned
      - "redact" -> PII masked before forwarding, AI response returned
      - "block"  -> dangerous content; 403 returned
    """
    # 1. Run detection engines
    secret_findings = inspect_prompt(request.prompt)
    pii_findings = inspect_pii(request.prompt)
    findings = secret_findings + pii_findings

    # 2. Risk + policy
    risk = calculate_risk(findings)
    decision = evaluate_policy(findings, risk=risk)

    # 3. Act on the decision
    if decision.action == "block":
        raise HTTPException(
            status_code=403,
            detail={
                "action": decision.action,
                "reason": decision.reason,
                "rules_applied": decision.rules_applied,
                "risk_level": risk.level,
                "risk_score": risk.score,
            },
        )

    # For allow / redact / alert: prepare the prompt to forward
    if decision.action == "redact":
        forwarded = redact_findings(request.prompt, findings)
    else:
        forwarded = request.prompt

    # 4. Call the provider (mock for now)
    provider_response = call_mock_provider(forwarded)

    # 5. Return the decision + response
    return ChatResponse(
        action=decision.action,
        response=provider_response.content,
        findings_count=len(findings),
        risk_level=risk.level,
        risk_score=risk.score,
        alert_emitted=decision.alert_emitted,
        rules_applied=decision.rules_applied,
        reason=decision.reason,
    )