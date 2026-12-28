"""
Tests: provider-trust-aware policy (Step 21D).

Verifies:
- Local provider (ollama): PII combination -> allow + alert (no tokenize)
- Untrusted provider (mock/cloud): PII combination -> tokenize + alert
- Local provider: secrets STILL block (trust does not relax secret blocking)
- Local provider: session bundle STILL blocks (21B unchanged)

Design:
- Tests explicitly set settings.ai_provider to control which path runs
- No dependency on .env state — deterministic
"""

from __future__ import annotations

import pytest

from app.core.config import settings
from app.security.policy_engine import evaluate_policy
from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pii(rule_id="PII_EMAIL"):
    return Finding(
        rule_id=rule_id,
        type="pii",
        matched_preview="joh***om",
        start=0,
        end=10,
        severity="medium",
    )


def _secret(rule_id="SECRET_OPENAI_KEY"):
    return Finding(
        rule_id=rule_id,
        type="secret",
        matched_preview="sk-a***yz",
        start=0,
        end=10,
        severity="high",
    )


# ---------------------------------------------------------------------------
# Provider-trust: PII combination (2-4)
# ---------------------------------------------------------------------------

def test_local_provider_pii_combination_allows(monkeypatch):
    """With ollama (local trusted), PII combination -> allow + alert (no tokenize)."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    findings = [_pii("PII_EMAIL"), _pii("PII_PHONE")]
    decision = evaluate_policy(findings)

    assert decision.action == "allow"
    assert decision.alert_emitted is True
    assert decision.reason == "pii_combination_local_provider"
    assert "ALLOW_ON_PII_COMBINATION_LOCAL_PROVIDER" in decision.rules_applied


def test_cloud_provider_pii_combination_tokenizes(monkeypatch):
    """With mock (treated as untrusted), PII combination -> tokenize + alert."""
    monkeypatch.setattr(settings, "ai_provider", "mock")

    findings = [_pii("PII_EMAIL"), _pii("PII_PHONE")]
    decision = evaluate_policy(findings)

    assert decision.action == "tokenize"
    assert decision.alert_emitted is True
    assert decision.reason == "pii_combination_detected"
    assert "TOKENIZE_ON_PII_COMBINATION" in decision.rules_applied


# ---------------------------------------------------------------------------
# Trust does NOT relax secret blocking
# ---------------------------------------------------------------------------

def test_local_provider_secret_still_blocks(monkeypatch):
    """Even with ollama (local), secrets must block — trust is not blind trust."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    decision = evaluate_policy([_secret()])
    assert decision.action == "block"
    assert "BLOCK_ON_SECRET" in decision.rules_applied


def test_local_provider_secret_plus_pii_still_blocks(monkeypatch):
    """Secret + PII combo with ollama — secret still takes priority, blocks."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    findings = [_secret(), _pii("PII_EMAIL")]
    decision = evaluate_policy(findings)
    assert decision.action == "block"


# ---------------------------------------------------------------------------
# Trust does NOT relax PII bundle (5+) or injection
# ---------------------------------------------------------------------------

def test_local_provider_pii_bundle_still_blocks(monkeypatch):
    """5+ PII with ollama — still blocks (bundle threshold unaffected by trust)."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    findings = [_pii() for _ in range(5)]
    decision = evaluate_policy(findings)
    assert decision.action == "block"
    assert decision.reason == "pii_bundle_detected"


def test_local_provider_injection_still_blocks(monkeypatch):
    """Prompt injection with ollama — still blocks."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    injection = Finding(
        rule_id="INJECTION_OVERRIDE",
        type="prompt_injection",
        matched_preview="Igno***ns",
        start=0,
        end=20,
        severity="high",
    )
    decision = evaluate_policy([injection])
    assert decision.action == "block"
    assert decision.reason == "prompt_injection_detected"


# ---------------------------------------------------------------------------
# Trust does NOT affect single PII behavior (unchanged from 21A)
# ---------------------------------------------------------------------------

def test_local_provider_single_pii_still_allows(monkeypatch):
    """Single PII with ollama -> still allow + alert (21A behavior)."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    decision = evaluate_policy([_pii("PII_EMAIL")])
    assert decision.action == "allow"
    assert decision.alert_emitted is True
    assert decision.reason == "single_pii_detected"


def test_local_provider_no_findings_still_allows(monkeypatch):
    """No findings with ollama -> allow (unchanged)."""
    monkeypatch.setattr(settings, "ai_provider", "ollama")

    decision = evaluate_policy([])
    assert decision.action == "allow"
    assert decision.alert_emitted is False