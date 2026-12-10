from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.models.models import generate_uuid
from app.database.session import Base


class BankFolder(Base):
    """
    Strictly user-managed two-level folder hierarchy (TOPIC -> YEAR).
    No system process or AI agent may auto-create or auto-assign folders.
    """

    __tablename__ = "bank_folders"
    __table_args__ = (
        UniqueConstraint("user_id", "parent_id", "normalized_name", name="uq_bank_folder_sibling"),
    )

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(String, ForeignKey("bank_folders.id", ondelete="CASCADE"), nullable=True, index=True)
    folder_type = Column(String, nullable=False)  # TOPIC | YEAR
    name = Column(String, nullable=False)
    normalized_name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="bank_folders")
    parent = relationship("BankFolder", remote_side=[id], backref="children")
    papers = relationship("Paper", back_populates="folder")
