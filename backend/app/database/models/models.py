import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey, JSON
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database.session import Base


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    hashed_password = Column(String, nullable=True)
    affiliation = Column(String, nullable=True)
    primary_field = Column(String, nullable=True)
    newsletter_subscribed = Column(Boolean, default=True)
    email_verified = Column(Boolean, default=False)
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    papers = relationship("Paper", back_populates="user", cascade="all, delete-orphan")
    background_profile = relationship(
        "UserBackgroundProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    oauth_accounts = relationship("OAuthAccount", back_populates="user", cascade="all, delete-orphan")
    bank_folders = relationship("BankFolder", back_populates="user", cascade="all, delete-orphan")
    projects = relationship("ResearchProject", back_populates="user", cascade="all, delete-orphan")
    tags = relationship("Tag", back_populates="user", cascade="all, delete-orphan")
    note_templates = relationship("NoteTemplate", back_populates="user", cascade="all, delete-orphan")
    notes = relationship("PaperNote", back_populates="user", cascade="all, delete-orphan")
    agent_runs = relationship("AgentRun", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("UserApiKey", back_populates="user", cascade="all, delete-orphan")


class Paper(Base):
    __tablename__ = "papers"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    folder_id = Column(String, ForeignKey("bank_folders.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String, nullable=False)
    authors = Column(JSON, default=list)  # list of author strings
    abstract = Column(Text, nullable=True)
    file_path = Column(String, nullable=False)
    content_sha256 = Column(String, nullable=True, index=True)
    file_size_bytes = Column(Integer, nullable=False)
    page_count = Column(Integer, default=0)
    doi = Column(String, nullable=True)
    publication_year = Column(Integer, nullable=True)
    venue = Column(String, nullable=True)
    source_type = Column(String, default="UPLOAD")  # UPLOAD, ARXIV, DOI
    source_url = Column(String, nullable=True)
    ocr_applied = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="papers")
    folder = relationship("BankFolder", back_populates="papers")
    sections = relationship("PaperSection", back_populates="paper", cascade="all, delete-orphan")
    chunks = relationship("PaperChunk", back_populates="paper", cascade="all, delete-orphan")
    equations = relationship("Equation", back_populates="paper", cascade="all, delete-orphan")
    figures = relationship("Figure", back_populates="paper", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="paper", cascade="all, delete-orphan")
    jobs = relationship("AnalysisJob", back_populates="paper", cascade="all, delete-orphan")
    results = relationship("AnalysisResult", back_populates="paper", cascade="all, delete-orphan")
    project_links = relationship("ProjectPaper", back_populates="paper", cascade="all, delete-orphan")
    notes = relationship("PaperNote", back_populates="paper", cascade="all, delete-orphan")


class PaperSection(Base):
    __tablename__ = "paper_sections"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    parent_section_id = Column(String, ForeignKey("paper_sections.id"), nullable=True)
    section_number = Column(String, nullable=True)
    title = Column(String, nullable=False)
    level = Column(Integer, default=1)  # 1 for major section, 2 for subsection
    order_index = Column(Integer, default=0)
    start_page = Column(Integer, default=1)
    end_page = Column(Integer, default=1)
    raw_content = Column(Text, nullable=False)

    paper = relationship("Paper", back_populates="sections")
    parent = relationship("PaperSection", remote_side=[id], backref="subsections")
    chunks = relationship("PaperChunk", back_populates="section", cascade="all, delete-orphan")


class PaperChunk(Base):
    __tablename__ = "paper_chunks"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    section_id = Column(String, ForeignKey("paper_sections.id"), nullable=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    start_char_idx = Column(Integer, default=0)
    end_char_idx = Column(Integer, default=0)
    embedding = Column(JSON, nullable=True)  # List of floats for vector embedding representation
    metadata_info = Column(JSON, default=dict)

    paper = relationship("Paper", back_populates="chunks")
    section = relationship("PaperSection", back_populates="chunks")


class Equation(Base):
    __tablename__ = "equations"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    section_id = Column(String, ForeignKey("paper_sections.id"), nullable=True)
    equation_number = Column(String, nullable=True)
    raw_text = Column(Text, nullable=False)
    latex = Column(Text, nullable=False)
    page_number = Column(Integer, default=1)
    surrounding_context = Column(Text, nullable=True)

    paper = relationship("Paper", back_populates="equations")


class Figure(Base):
    __tablename__ = "figures"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    figure_number = Column(String, nullable=True)
    caption = Column(Text, nullable=True)
    image_path = Column(String, nullable=True)
    width_px = Column(Integer, default=0)
    height_px = Column(Integer, default=0)
    sent_to_llm = Column(Boolean, default=False)
    page_number = Column(Integer, default=1)
    figure_type = Column(String, default="figure")  # figure or table

    paper = relationship("Paper", back_populates="figures")


class Citation(Base):
    __tablename__ = "citations"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    citation_key = Column(String, nullable=True)
    title = Column(String, nullable=False)
    authors = Column(JSON, default=list)
    year = Column(Integer, nullable=True)
    venue = Column(String, nullable=True)
    doi = Column(String, nullable=True)
    url = Column(String, nullable=True)
    citation_context = Column(Text, nullable=True)
    raw_reference = Column(Text, nullable=False)

    paper = relationship("Paper", back_populates="citations")


class RelatedPaper(Base):
    __tablename__ = "related_papers"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    authors = Column(JSON, default=list)
    year = Column(Integer, nullable=True)
    abstract = Column(Text, nullable=True)
    venue = Column(String, nullable=True)
    citation_count = Column(Integer, default=0)
    url = Column(String, nullable=True)
    relationship_type = Column(String, default="cited")


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False)
    status = Column(String, default="UPLOADING")  # UPLOADING, PARSING, CHUNKING, EMBEDDING, ANALYZING, VALIDATING, COMPLETED, FAILED
    current_step = Column(String, default="Initializing")
    progress_percentage = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    paper = relationship("Paper", back_populates="jobs")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id"), nullable=False, index=True)
    profile_hash = Column(String, nullable=True, index=True)
    profile_snapshot = Column(JSON, default=dict)
    section_count = Column(Integer, default=5)
    thinking_mode = Column(String, default="off")
    model_used = Column(String, nullable=True)
    comprehension_document = Column(JSON, default=dict)
    section_overview = Column(JSON, default=dict)
    math_visuals = Column(JSON, default=dict)
    related_research = Column(JSON, default=dict)
    validation_status = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    paper = relationship("Paper", back_populates="results")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    job_id = Column(String, ForeignKey("analysis_jobs.id", ondelete="SET NULL"), nullable=True)
    paper_id = Column(String, ForeignKey("papers.id", ondelete="SET NULL"), nullable=True, index=True)
    agent_name = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    thinking_mode = Column(String, default="off")
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    latency_seconds = Column(Float, default=0.0)
    status = Column(String, default="COMPLETED")  # COMPLETED, FAILED, RETRIED
    error_log = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="agent_runs")


class Visualization(Base):
    __tablename__ = "visualizations"

    id = Column(String, primary_key=True, default=generate_uuid)
    paper_id = Column(String, ForeignKey("papers.id", ondelete="CASCADE"), nullable=False)
    equation_id = Column(String, ForeignKey("equations.id", ondelete="SET NULL"), nullable=True)
    title = Column(String, nullable=False)
    vis_type = Column(String, nullable=False)  # function, probability_distribution, data_flow, conceptual
    is_conceptual = Column(Boolean, default=False)
    spec = Column(JSON, default=dict)
    image_url = Column(String, nullable=True)
    svg_content = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)