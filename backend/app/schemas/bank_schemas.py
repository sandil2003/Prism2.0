from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class FolderCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    folder_type: Literal["TOPIC", "YEAR"]
    parent_id: Optional[str] = None


class FolderRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class FolderResponse(BaseModel):
    id: str
    user_id: str
    parent_id: Optional[str] = None
    folder_type: str
    name: str
    paper_count: int = 0
    created_at: datetime


class TopicFolderTreeItem(BaseModel):
    id: str
    name: str
    folder_type: str = "TOPIC"
    paper_count: int = 0
    years: List[FolderResponse] = Field(default_factory=list)
    created_at: datetime


class FolderTreeResponse(BaseModel):
    topics: List[TopicFolderTreeItem] = Field(default_factory=list)
    unfiled_count: int = 0


class FolderDeleteImpact(BaseModel):
    folder_id: str
    deleted: bool
    papers_affected: int
    project_links_affected: int
    notes_affected: int
    message: str


class MovePaperRequest(BaseModel):
    folder_id: Optional[str] = None  # None moves paper to manual Unfiled area
