from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    analysis_status: Mapped[str] = mapped_column(String(40), default="未分析", nullable=False)
    analysis_result: Mapped[str] = mapped_column(Text, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    last_viewed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    tags = relationship("Tag", secondary="note_tags", back_populates="notes")
    files = relationship("UploadedFile", back_populates="note")
    activities = relationship("Activity", back_populates="note", cascade="all, delete-orphan")
