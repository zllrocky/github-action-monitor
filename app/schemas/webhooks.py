from pydantic import BaseModel, ConfigDict
from enum import StrEnum

class ActionStatus(StrEnum):
    COMPLETED = 'completed'
    IN_PROGRESS = 'in_progress'
    REQUESTED = 'requested'


class RepositorySchema(BaseModel):
    model_config = ConfigDict(extra='ignore')
    full_name: str


class WorkFlowRunSchema(BaseModel):
    model_config = ConfigDict(extra='ignore')
    id: int
    run_number: int
    name: str
    head_branch: str | None = None
    head_sha: str
    status: str
    conclusion: str | None = None
    html_url: str


class WorkflowRunPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: str
    workflow_run: WorkFlowRunSchema
    repository: RepositorySchema
