from typing import Literal

from pydantic import BaseModel, Field


class IncidentRequest(BaseModel):
    incident: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="A description of the production incident.",
    )


class ToolRunDiagnostic(BaseModel):
    tool: str
    status: Literal["success", "failed", "timed_out"]
    duration_ms: float = Field(ge=0.0)
    result_count: int = Field(ge=0)
    accepted_count: int = Field(ge=0)
    error_type: str | None = None


class InvestigationStage(BaseModel):
    stage: str
    status: Literal["success", "failed", "timed_out"]
    duration_ms: float = Field(ge=0.0)
    error_type: str | None = None


class IncidentResponse(BaseModel):
    incident: str
    diagnosis: str
    evidence: list[dict] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    possible_causes: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    verification_steps: list[str] = Field(default_factory=list)
    tool_diagnostics: list[ToolRunDiagnostic] = Field(
        default_factory=list
    )
    investigation_id: str | None = None
    stages: list[InvestigationStage] = Field(default_factory=list)
