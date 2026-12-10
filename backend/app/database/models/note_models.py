from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database.models.models import generate_uuid
from app.database.session import Base


class NoteTemplate(Base):
    """Structured note template (built-in preset or user-defined custom schema)."""

    __tablename__ = "note_templates"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    is_system_preset = Column(Boolean, default=False)
    is_default = Column(Boolean, default=False)
    version = Column(Integer, default=1)
    fields_schema = Column(JSON, default=list)  # list of {field_id, label, helper_prompt, field_type, required}
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="note_templates")
    notes = relationship("PaperNote", back_populates="template")


class PaperNote(Base):
    """Structured Markdown+KaTeX note attached to a paper (and optionally section/project)."""

    __tablename__ = "paper_notes"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    paper_id = Column(String, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True)
    template_id = Column(String, ForeignKey("note_templates.id", ondelete="SET NULL"), nullable=True)
    section_id = Column(String, ForeignKey("paper_sections.id", ondelete="SET NULL"), nullable=True)
    project_id = Column(String, ForeignKey("research_projects.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String, default="Research Notes")
    template_version = Column(Integer, default=1)
    template_snapshot = Column(JSON, default=list)  # preserves field schema if template changes later
    content_json = Column(JSON, default=dict)  # {field_id: value}
    rendered_markdown = Column(Text, default="")
    revision = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="notes")
    paper = relationship("Paper", back_populates="notes")
    template = relationship("NoteTemplate", back_populates="notes")
    project = relationship("ResearchProject", back_populates="notes")
