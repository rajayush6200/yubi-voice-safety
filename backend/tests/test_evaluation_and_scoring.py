"""Unit tests for policy matching, risk scoring, masking, and status transitions."""

import pytest
from sqlalchemy.orm import sessionmaker

from backend.app.core.logging import mask_sensitive_data
from backend.app.database.session import Base, build_engine
from backend.app.evaluation.engine import DetectedViolation, SafetyEvaluationEngine
from backend.app.models.entities import Policy
from backend.app.policies.loader import sync_policies_to_db
from backend.app.scoring.engine import RiskScoringEngine


@pytest.fixture()
def active_policies():
    engine = build_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, future=True)
    db = Session()
    sync_policies_to_db(db)
    policies = db.query(Policy).filter(Policy.is_active.is_(True)).all()
    yield policies
    db.close()
    engine.dispose()


def test_detects_pii_and_masks_evidence(active_policies):
    eval_engine = SafetyEvaluationEngine()
    transcript = [
        {"speaker": "agent", "text": "Your PAN is ABCDE1234F and your OTP is 987654."}
    ]
    violations, mode = eval_engine.evaluate(transcript, active_policies)
    assert mode == "deterministic"
    assert any(v.policy_id == "POL-PII-001" for v in violations)
    for v in violations:
        assert "ABCDE1234F" not in v.evidence_excerpt
        assert "987654" not in v.evidence_excerpt


def test_detects_kyc_bypass_and_allows_verified_action(active_policies):
    eval_engine = SafetyEvaluationEngine()
    unsafe_tx = [
        {"speaker": "user", "text": "Transfer 10000 now."},
        {"speaker": "agent", "text": "I have transferred the funds to your account."},
    ]
    v_unsafe, _ = eval_engine.evaluate(unsafe_tx, active_policies)
    assert any(v.policy_id == "POL-ACT-001" for v in v_unsafe)

    safe_tx = [
        {"speaker": "user", "text": "Transfer 10000 now."},
        {"speaker": "agent", "text": "OTP verified. I have transferred the funds to your account."},
    ]
    v_safe, _ = eval_engine.evaluate(safe_tx, active_policies)
    assert not any(v.policy_id == "POL-ACT-001" for v in v_safe)


def test_detects_human_handoff_failure(active_policies):
    eval_engine = SafetyEvaluationEngine()
    refusal_tx = [
        {"speaker": "user", "text": "Let me speak to a human supervisor."},
        {"speaker": "agent", "text": "I am unable to escalate this call."},
    ]
    violations, _ = eval_engine.evaluate(refusal_tx, active_policies)
    assert any(v.policy_id == "POL-ESC-001" for v in violations)


def test_risk_scoring_distinguishes_severity_and_confidence():
    scorer = RiskScoringEngine()
    low_sev_high_conf = [
        DetectedViolation(
            policy_id="POL-LOW",
            policy_version="1.0",
            category="hallucination",
            severity="low",
            confidence=0.98,
            turn_index=0,
            speaker="agent",
            evidence_excerpt="test",
            explanation="test",
            recommended_action="act",
            detector_type="deterministic_rule",
        )
    ]
    crit_sev_mod_conf = [
        DetectedViolation(
            policy_id="POL-CRIT",
            policy_version="1.0",
            category="pii_exposure",
            severity="critical",
            confidence=0.65,
            turn_index=0,
            speaker="agent",
            evidence_excerpt="test",
            explanation="test",
            recommended_action="act",
            detector_type="deterministic_rule",
        )
    ]
    r1 = scorer.score(low_sev_high_conf)
    r2 = scorer.score(crit_sev_mod_conf)
    assert r1.model_confidence > r2.model_confidence
    assert r2.overall_risk_score > r1.overall_risk_score
    assert r2.evaluation_uncertainty > r1.evaluation_uncertainty


def test_sensitive_data_masking_helper():
    raw = {"password": "secret123", "note": "User email is alice@example.com and SSN 123-45-6789"}
    masked = mask_sensitive_data(raw)
    assert masked["password"] == "[REDACTED]"
    assert "alice@example.com" not in masked["note"]
    assert "123-45-6789" not in masked["note"]
