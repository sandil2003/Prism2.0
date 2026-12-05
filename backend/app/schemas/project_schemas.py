from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

ReadingStatus = Literal["TO_READ", "READING", "READ", "KEY_REF"]
PriorityLevel = Literal["LOW", "MEDIUM", "HIGH"]


class ProjectCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: Optional[str] = None
    research_question: Optional[str] = None


class ProjectUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = None
    research_question: Optional[str] = None
    is_archived: Optional[bool] = None


class ProjectResponse(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str] = None
    research_question: Optional[str] = None
    is_archived: bool = False
    paper_count: int = 0
    created_at: datetime
    updated_at: datetime


class CollectionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    parent_collection_id: Optional[str] = None
    sort_order: int = 0


class CollectionUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    parent_collection_id: Optional[str] = None
    sort_order: Optional[int] = None


class CollectionResponse(BaseModel):
    id: str
    project_id: str
    parent_collection_id: Optional[str] = None
    name: str
    sort_order: int = 0


class TagCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    color: str = Field(default="#4F46E5", max_length=20)


class TagUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=60)
    color: Optional[str] = Field(default=None, max_length=20)


class TagResponse(BaseModel):
    id: str
    name: str
    color: str


class ProjectPaperLinkRequest(BaseModel):
    paper_id: str
    collection_id: Optional[str] = None
    reading_status: ReadingStatus = "TO_READ"
    priority: PriorityLevel = "MEDIUM"
    tag_ids: List[str] = Field(default_factory=list)


class ProjectPaperUpdateRequest(BaseModel):
    collection_id: Optional[str] = None
    clear_collection: bool = False
    reading_status: Optional[ReadingStatus] = None
    priority: Optional[PriorityLevel] = None
    tag_ids: Optional[List[str]] = None


class ProjectPaperResponse(BaseModel):
    id: str
    project_id: str
    paper_id: str
    collection_id: Optional[str] = None
    reading_status: str
    priority: str
    paper_title: str
    paper_authors: List[str] = Field(default_factory=list)
    publication_year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    tags: List[TagResponse] = Field(default_factory=list)
    added_at: datetime
