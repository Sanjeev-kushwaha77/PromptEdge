"""
PromptEdge — Chat API Endpoint

POST /api/chat — the end-to-end gateway endpoint.

Pipeline:
    prompt
      -> prompt_inspection (secret + injection detection)
      -> dlp_engine (PII detection)
      -> risk_scoring (aggregate)
      -> policy_engine (allow / block / redact / alert)
      -> action:
           allow  -> forward to provider -> inspect response -> return
           redact -> redact spans, forward -> inspect response -> return
           block  -> return 403 with decision details
           alert  -> forward + emit async alert
      -> response_inspection (secret + PII + injection on AI output)

Auth: X-API-Key header required (Step 19).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.authentication.dependencies import get_current_client
from app.core.config import settings
from app.database.models import Client
from app.providers.mock_adapter import call_mock_provider
from app.providers.ollama_adapter import call_ollama_provider
from app.security.dlp_engine import inspect_pii
from app.security.policy_engine import evaluate_policy
from app.security.prompt_inspection import inspect_prompt
from app.security.redaction import redact_findings
from app.security.response_inspection import inspect_response
from app.security.risk_scoring import calculate_risk

router = APIRouter(prefix="/api", tags=["chat"])


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=10000)
    model: str | None = Field(default=None, description="target model id")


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
def chat(
    request: ChatRequest,
    client: Client = Depends(get_current_client),
) -> ChatResponse:
    """
    Inspect a prompt, apply policy, call the model, inspect the response.

    Requires: X-API-Key header with a valid gateway-issued API key.

    Response action:
      - "allow"  -> prompt safe, AI response returned
      - "redact" -> PII masked before forwarding, AI response returned
      - "block"  -> dangerous content; 403 returned
    """
    # 1. Run detection engines on the PROMPT
    secret_findings = inspect_prompt(request.prompt)
    pii_findings = inspect_pii(request.prompt)
    findings = secret_findings + pii_findings

    # 2. Risk + policy decision
    risk = calculate_risk(findings)
    decision = evaluate_policy(findings, risk=risk)

    # 3. Block the prompt if policy says so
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

    # 4. Prepare the prompt to forward (redact if needed)
    if decision.action == "redact":
        forwarded = redact_findings(request.prompt, findings)
    else:
        forwarded = request.prompt

    # 5. Call the configured provider (mock or ollama)
    if settings.ai_provider == "ollama":
        provider_response = call_ollama_provider(forwarded, model=request.model)
    else:
        provider_response = call_mock_provider(forwarded)

    # 6. Inspect the AI RESPONSE (paper §3.1 Objective 5)
    response_findings = inspect_response(provider_response.content)
    if response_findings:
        response_risk = calculate_risk(response_findings)
        response_decision = evaluate_policy(response_findings, risk=response_risk)
        if response_decision.action == "block":
            raise HTTPException(
                status_code=502,
                detail={
                    "action": "block",
                    "reason": "response_leak_detected",
                    "rules_applied": response_decision.rules_applied,
                    "risk_level": response_risk.level,
                    "findings_count": len(response_findings),
                },
            )

    # 7. Return the decision + response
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