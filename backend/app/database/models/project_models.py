from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.models.models import generate_uuid
from app.database.session import Base


class ResearchProject(Base):
    """Zotero-style thematic workspace referencing papers without duplication."""

    __tablename__ = "research_projects"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    research_question = Column(Text, nullable=True)
    is_archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="projects")
    collections = relationship("ProjectCollection", back_populates="project", cascade="all, delete-orphan")
    paper_links = relationship("ProjectPaper", back_populates="project", cascade="all, delete-orphan")
    notes = relationship("PaperNote", back_populates="project")


class ProjectCollection(Base):
    """Nested sub-collection inside a ResearchProject."""

    __tablename__ = "project_collections"

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_collection_id = Column(String, ForeignKey("project_collections.id", ondelete="CASCADE"), nullable=True)
    name = Column(String, nullable=False)
    sort_order = Column(Integer, default=0)

    project = relationship("ResearchProject", back_populates="collections")
    parent = relationship("ProjectCollection", remote_side=[id], backref="children")
    paper_links = relationship("ProjectPaper", back_populates="collection")


class ProjectPaper(Base):
    """Many-to-many reference linking a Paper Bank paper into a ResearchProject."""

    __tablename__ = "project_papers"
    __table_args__ = (UniqueConstraint("project_id", "paper_id", name="uq_project_paper"),)

    id = Column(String, primary_key=True, default=generate_uuid)
    project_id = Column(String, ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False, index=True)
    paper_id = Column(String, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True)
    collection_id = Column(String, ForeignKey("project_collections.id", ondelete="SET NULL"), nullable=True)
    reading_status = Column(String, default="TO_READ")  # TO_READ, READING, READ, KEY_REF
    priority = Column(String, default="MEDIUM")  # LOW, MEDIUM, HIGH
    added_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("ResearchProject", back_populates="paper_links")
    paper = relationship("Paper", back_populates="project_links")
    collection = relationship("ProjectCollection", back_populates="paper_links")
    tag_links = relationship("ProjectPaperTag", back_populates="project_paper", cascade="all, delete-orphan")


class Tag(Base):
    """User-defined color-coded tag applied within Research Projects."""

    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("user_id", "normalized_name", name="uq_user_tag_name"),)

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    normalized_name = Column(String, nullable=False)
    color = Column(String, default="#4F46E5")

    user = relationship("User", back_populates="tags")
    paper_links = relationship("ProjectPaperTag", back_populates="tag", cascade="all, delete-orphan")


class ProjectPaperTag(Base):
    """Join table between ProjectPaper and Tag."""

    __tablename__ = "project_paper_tags"

    project_paper_id = Column(
        String, ForeignKey("project_papers.id", ondelete="CASCADE"), primary_key=True
    )
    tag_id = Column(String, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)

    project_paper = relationship("ProjectPaper", back_populates="tag_links")
    tag = relationship("Tag", back_populates="paper_links")
