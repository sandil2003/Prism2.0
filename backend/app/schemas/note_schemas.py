from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

TemplateFieldType = Literal["markdown", "bullet_list", "rating", "key_value"]


class TemplateFieldSchema(BaseModel):
    field_id: str = Field(..., min_length=1, max_length=60)
    label: str = Field(..., min_length=1, max_length=120)
    helper_prompt: str = ""
    field_type: TemplateFieldType = "markdown"
    required: bool = False


class NoteTemplateCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None
    fields_schema: List[TemplateFieldSchema] = Field(..., min_length=1)


class NoteTemplateUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = None
    fields_schema: Optional[List[TemplateFieldSchema]] = Field(default=None, min_length=1)


class NoteTemplateResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    is_system_preset: bool = False
    is_default: bool = False
    version: int = 1
    fields_schema: List[TemplateFieldSchema] = Field(default_factory=list)
    created_at: datetime


class PaperNoteCreateRequest(BaseModel):
    template_id: Optional[str] = None  # falls back to default preset if omitted
    section_id: Optional[str] = None
    project_id: Optional[str] = None
    title: str = Field(default="Research Notes", max_length=180)
    content_json: Dict[str, Any] = Field(default_factory=dict)


class PaperNoteUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=180)
    section_id: Optional[str] = None
    project_id: Optional[str] = None
    content_json: Optional[Dict[str, Any]] = None
    expected_revision: int = Field(..., ge=1)


class PaperNoteResponse(BaseModel):
    id: str
    user_id: str
    paper_id: str
    template_id: Optional[str] = None
    section_id: Optional[str] = None
    project_id: Optional[str] = None
    title: str
    template_version: int
    template_snapshot: List[TemplateFieldSchema] = Field(default_factory=list)
    content_json: Dict[str, Any] = Field(default_factory=dict)
    rendered_markdown: str = ""
    revision: int
    created_at: datetime
    updated_at: datetime
