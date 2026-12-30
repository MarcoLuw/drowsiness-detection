from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime

from schema.base import Probability, StrictModel
from schema.model_answer import Observations


class CaseStatus(StrEnum):
    PENDING = "pending"
    ALLOWED = "allowed"
    DENIED = "denied"


class Decision(StrEnum):
    ALLOW = "allow"
    DENY = "deny"


class CaseCreate(StrictModel):
    check_id: UUID
    p_drowsy: Probability
    threshold: Probability
    observations: Observations


class CaseResponse(CaseCreate):
    status: CaseStatus
    created_at: AwareDatetime
    decided_at: AwareDatetime | None = None


class DecisionRequest(StrictModel):
    decision: Decision
