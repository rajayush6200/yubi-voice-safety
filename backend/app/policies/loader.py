"""Policy loader, version manager, and database synchronization."""

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Tuple
import yaml
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.models.entities import Policy


def load_policy_definitions(policy_dir: str | None = None) -> Tuple[str, List[Dict]]:
    """Load YAML policy definitions from the configured directory."""
    cfg = get_settings()
    base_dir = Path(policy_dir or cfg.policy_dir)
    if not base_dir.is_absolute():
        # Resolve relative to repository root
        repo_root = Path(__file__).resolve().parents[3]
        base_dir = repo_root / base_dir

    policies: List[Dict] = []
    bundle_version = "2026.1.0"

    if not base_dir.exists():
        return bundle_version, policies

    for yaml_file in sorted(base_dir.glob("*.yaml")):
        with yaml_file.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        if "bundle_version" in data:
            bundle_version = str(data["bundle_version"])
        for item in data.get("policies", []):
            policies.append(item)

    return bundle_version, policies


def sync_policies_to_db(db: Session, policy_dir: str | None = None) -> str:
    """Ensure all YAML-defined policies exist in the database without overwriting user toggles."""
    bundle_version, definitions = load_policy_definitions(policy_dir)
    for item in definitions:
        existing = db.get(Policy, item["id"])
        if existing is None:
            db.add(
                Policy(
                    id=item["id"],
                    name=item["name"],
                    category=item["category"],
                    severity=item["severity"],
                    version=str(item.get("version", "1.0.0")),
                    description=item["description"],
                    is_active=bool(item.get("is_active", True)),
                    rules_json=item.get("rules", {}),
                    recommended_action=item["recommended_action"],
                )
            )
        else:
            # Update rule definitions and description if YAML version changed,
            # while preserving admin runtime toggles on is_active/severity if already customized.
            if existing.version != str(item.get("version", "1.0.0")):
                existing.name = item["name"]
                existing.category = item["category"]
                existing.description = item["description"]
                existing.rules_json = item.get("rules", {})
                existing.recommended_action = item["recommended_action"]
                existing.version = str(item.get("version", "1.0.0"))
    db.commit()
    return bundle_version


def compute_active_policy_version(db: Session, base_version: str = "2026.1.0") -> str:
    """Compute a deterministic version fingerprint of all active policies."""
    active_policies = (
        db.query(Policy).filter(Policy.is_active.is_(True)).order_by(Policy.id).all()
    )
    signature_payload = [
        {"id": p.id, "version": p.version, "severity": p.severity}
        for p in active_policies
    ]
    digest = hashlib.sha256(
        json.dumps(signature_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()[:8]
    return f"{base_version}+{digest}"
