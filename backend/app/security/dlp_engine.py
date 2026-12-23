"""
PromptEdge — DLP Engine: PII Detection via Microsoft Presidio

Detects PII (emails, phone numbers, person names) using Presidio.
This is LAYER 1 of the proposed layered inspection (paper §5):
  - Layer 0 (baseline): regex secret detection (prompt_inspection.py)
  - Layer 1 (this file): Presidio PII detection
  - Optional later: ML classifier

Design:
- Returns Finding objects in the SAME shape as prompt_inspection.py
  so the policy engine can treat both engines uniformly.
- type = "pii" (vs "secret" from prompt_inspection).
- Privacy: masked preview only, never full PII (paper §12).
- Model: uses en_core_web_sm (small, ~12 MB) instead of Presidio's default
  en_core_web_lg (~400 MB) to keep the prototype lightweight and fast.
"""

from __future__ import annotations

from typing import List

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider

from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Lazy singleton for Presidio AnalyzerEngine
# ---------------------------------------------------------------------------
_analyzer: AnalyzerEngine | None = None


def _get_analyzer() -> AnalyzerEngine:
    """
    Return the Presidio AnalyzerEngine, initialized with en_core_web_sm.

    We explicitly configure the small spaCy model (not Presidio's default
    en_core_web_lg) to avoid a 400 MB download and speed up startup.
    """
    global _analyzer
    if _analyzer is None:
        nlp_configuration = {
            "nlp_engine_name": "spacy",
            "models": [
                {"lang_code": "en", "model_name": "en_core_web_sm"},
            ],
        }
        nlp_engine = NlpEngineProvider(
            nlp_configuration=nlp_configuration
        ).create_engine()
        _analyzer = AnalyzerEngine(nlp_engine=nlp_engine)
    return _analyzer


# ---------------------------------------------------------------------------
# Mapping Presidio entity names → our rule_id convention
# ---------------------------------------------------------------------------

_ENTITY_MAP = {
    "EMAIL_ADDRESS": "PII_EMAIL",
    "PHONE_NUMBER": "PII_PHONE",
    "PERSON": "PII_PERSON_NAME",
    "CREDIT_CARD": "PII_CREDIT_CARD",
    "IP_ADDRESS": "PII_IP_ADDRESS",
}


def _mask_preview(text: str) -> str:
    """Safe preview of matched PII."""
    n = len(text)
    if n < 8:
        return "*" * n
    return f"{text[:3]}***{text[-2:]}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def inspect_pii(text: str) -> List[Finding]:
    """
    Run Presidio PII detection against `text`.

    Returns a list of Finding objects. Empty list = no PII detected.
    """
    if not text:
        return []

    analyzer = _get_analyzer()

    results = analyzer.analyze(
        text=text,
        language="en",
        entities=list(_ENTITY_MAP.keys()),
    )

    findings: List[Finding] = []
    for r in results:
        matched = text[r.start : r.end]
        findings.append(
            Finding(
                rule_id=_ENTITY_MAP.get(r.entity_type, f"PII_{r.entity_type}"),
                type="pii",
                matched_preview=_mask_preview(matched),
                start=r.start,
                end=r.end,
                severity="medium",
            )
        )

    return findings