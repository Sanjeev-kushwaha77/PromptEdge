"""
PromptEdge — Evidence Snippet Generator (Step 22A)

Generates privacy-safe evidence snippets for each finding:
- ~40-60 char context window around the finding
- Sensitive value masked (never raw)
- Stored in event_evidence table (one row per finding per event)

Design (paper §12 + evidence investigation principle):
- Preserves surrounding context so analyst can judge TP/FP
- Masks the matched value (first/last chars only)
- NEVER stores full prompt/response
- NEVER stores tokenization mapping

Public API:
- generate_snippet(text, finding, context_chars=20) -> str
- build_evidence_records(findings, text, stage) -> list[dict]
- record_evidence(db, event_id, evidence_list) -> int
"""

from __future__ import annotations

from typing import List

from sqlalchemy.orm import Session as DBSession

from app.database.models import EventEvidence
from app.security.prompt_inspection import Finding


# ---------------------------------------------------------------------------
# Detector names — used as `detector` field in evidence
# ---------------------------------------------------------------------------

def _detector_for(finding: Finding) -> str:
    """Infer detector name from finding type + rule_id."""
    if finding.type == "secret":
        return "regex_secret"
    if finding.type == "prompt_injection":
        return "injection_regex"
    if finding.type == "pii":
        if finding.rule_id.startswith("PII_"):
            return "presidio_pii"
    return "unknown"


def _mask_value(value: str) -> str:
    """
    Mask a matched sensitive value for display in the snippet.
    - length < 8 → all asterisks
    - length 8-12 → first 2 + *** + last 1
    - length > 12 → first 3 + *** + last 2
    """
    n = len(value)
    if n < 8:
        return "*" * n
    if n <= 12:
        return f"{value[:2]}***{value[-1:]}"
    return f"{value[:3]}***{value[-2:]}"


# ---------------------------------------------------------------------------
# Snippet generator
# ---------------------------------------------------------------------------

def generate_snippet(
    text: str,
    finding: Finding,
    context_chars: int = 20,
) -> str:
    """
    Return a short masked snippet with context around the finding.

    Example:
        text: "Please email john@acme.com about the invoice"
        finding at [14, 27]: "john@acme.com"
        snippet: "…email jo***om about the inv…"

    Context is capped at context_chars on each side.
    Sensitive value is masked — never raw.
    Ellipsis (…) added if truncated on that side.
    """
    if not text:
        return ""

    start = max(0, finding.start)
    end = min(len(text), finding.end)
    if start >= end:
        return ""

    matched = text[start:end]
    masked = _mask_value(matched)

    # Context before
    before_start = max(0, start - context_chars)
    before = text[before_start:start]
    if before_start > 0:
        before = "…" + before

    # Context after
    after_end = min(len(text), end + context_chars)
    after = text[end:after_end]
    if after_end < len(text):
        after = after + "…"

    return f"{before}{masked}{after}"


# ---------------------------------------------------------------------------
# Build evidence records (list of dicts — ready to insert)
# ---------------------------------------------------------------------------

def build_evidence_records(
    findings: List[Finding],
    text: str,
    stage: str,
) -> List[dict]:
    """
    Build a list of evidence record dicts (one per finding).

    Args:
        findings: Finding objects (from inspect_prompt + inspect_pii + inspect_response)
        text: original prompt (or response) text — used to extract context
        stage: "incoming_prompt" or "ai_response"

    Returns:
        list of dicts — pass to record_evidence(db, event_id, records)
    """
    records: List[dict] = []
    for f in findings:
        snippet = generate_snippet(text, f)
        if not snippet:
            continue
        records.append({
            "detector": _detector_for(f),
            "category": f.type,
            "rule_id": f.rule_id,
            "inspection_stage": stage,
            "masked_snippet": snippet,
            "start_offset": f.start,
            "end_offset": f.end,
            "confidence": None,  # optional — Presidio returns score but Finding doesn't carry it yet
        })
    return records


# ---------------------------------------------------------------------------
# Persist
# ---------------------------------------------------------------------------

def record_evidence(
    db: DBSession,
    event_id: int,
    records: List[dict],
) -> int:
    """
    Persist evidence records for one audit event.

    Returns count inserted.
    """
    if not records:
        return 0

    rows = [EventEvidence(event_id=event_id, **rec) for rec in records]
    db.add_all(rows)
    db.commit()
    return len(rows)