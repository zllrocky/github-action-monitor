from pydantic import BaseModel, ConfigDict, Field
from enum import StrEnum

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
    head_branch: str
    head_sha: str
    status: str
    conclusion: str | None = None
    html_url: str = Field(min_length=1)
    workflow_path: str


class WorkflowRunPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: WorkflowRunAction
    workflow_run: WorkFlowRunSchema
    repository: RepositorySchema
