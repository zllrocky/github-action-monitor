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
    model_config = ConfigDict(extra='ignore', populate_by_name=True)
    run_number: int
    name: str = Field(min_length=1, max_length=255)
    head_branch: str | None = Field(default=None, max_length=255)
    head_sha: str = Field(min_length=1, max_length=64)
    status: str
    conclusion: WorkflowRunConclusion | None = None
    html_url: str = Field(min_length=1, max_length=512)
    workflow_path: str = Field(
        min_length=1,
        max_length=255,
        validation_alias='path',
    )


class WorkflowRunPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: WorkflowRunAction
    workflow_run: WorkFlowRunSchema
    repository: RepositorySchema
