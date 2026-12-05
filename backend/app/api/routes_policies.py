"""Policy management routes (list, create, update severity/activation)."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.security import AuthenticatedUser, get_current_user, require_roles
from backend.app.database.session import get_db
from backend.app.models.entities import Policy
from backend.app.schemas.schemas import PolicyCreateRequest, PolicyOut, PolicyUpdateRequest

router = APIRouter(prefix="/policies", tags=["Policy Engine"])


@router.get("", response_model=List[PolicyOut])
def list_policies(
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(get_current_user),
) -> List[PolicyOut]:
    policies = db.query(Policy).order_by(Policy.id).all()
    return [PolicyOut.model_validate(p) for p in policies]


@router.post("", response_model=PolicyOut, status_code=status.HTTP_201_CREATED)
def create_policy(
    payload: PolicyCreateRequest,
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(require_roles(["admin"])),
) -> PolicyOut:
    if db.get(Policy, payload.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Policy {payload.id} already exists",
        )
    policy = Policy(
        id=payload.id,
        name=payload.name,
        category=payload.category,
        severity=payload.severity,
        version=payload.version,
        description=payload.description,
        is_active=payload.is_active,
        rules_json=payload.rules_json,
        recommended_action=payload.recommended_action,
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return PolicyOut.model_validate(policy)


@router.patch("/{policy_id}", response_model=PolicyOut)
def update_policy(
    policy_id: str,
    payload: PolicyUpdateRequest,
    db: Session = Depends(get_db),
    _user: AuthenticatedUser = Depends(require_roles(["admin", "auditor"])),
) -> PolicyOut:
    policy = db.get(Policy, policy_id)
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    if payload.severity is not None:
        policy.severity = payload.severity
    if payload.is_active is not None:
        policy.is_active = payload.is_active
    if payload.recommended_action is not None:
        policy.recommended_action = payload.recommended_action
    db.commit()
    db.refresh(policy)
    return PolicyOut.model_validate(policy)
