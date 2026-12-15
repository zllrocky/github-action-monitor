from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models.deliveries import WorkflowRunConclusion


class WorkflowRunAction(StrEnum):
    REQUESTED = 'requested'
    IN_PROGRESS = 'in_progress'
    COMPLETED = 'completed'


class RepositorySchema(BaseModel):
    model_config = ConfigDict(extra='ignore')
    full_name: str = Field(min_length=1)


class WorkFlowRunSchema(BaseModel):
    model_config = ConfigDict(extra='ignore')
    run_number: int
    name: str = Field(min_length=1)
    path: str = Field(min_length=1, max_length=255)
    head_branch: str | None = None
    head_sha: str = Field(min_length=1, max_length=64)
    conclusion: WorkflowRunConclusion | None = None
    html_url: str = Field(min_length=1)


class WorkflowRunPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: WorkflowRunAction
    workflow_run: WorkFlowRunSchema
    repository: RepositorySchema
