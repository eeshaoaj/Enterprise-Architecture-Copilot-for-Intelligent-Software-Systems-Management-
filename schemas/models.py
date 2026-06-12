from __future__ import annotations
from typing import Optional, Any, Dict
from pydantic import BaseModel


class WorkflowResult(BaseModel):
    route:                str
    entity_result:        Dict[str, Any]         = {}
    orchestration_result: Dict[str, Any]         = {}
    capability_result:    Optional[str]          = None
    apm_result:           Optional[str]          = None
    assessment_result:    Optional[str]          = None
    needs_user_input:     bool                   = False
    prompt:               Optional[str]          = None
