from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.tag import TagRead


class NoteBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = ""
    summary: str | None = None
    analysis_status: str = "未分析"
    analysis_result: str | None = None
    is_favorite: bool = False


class NoteCreate(NoteBase):
    tag_ids: list[int] = []


class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    summary: str | None = None
    is_favorite: bool | None = None
    tag_ids: list[int] | None = None


class NoteRead(NoteBase):
    id: int
    created_at: datetime
    updated_at: datetime
    last_viewed_at: datetime | None = None
    tags: list[TagRead] = []

    model_config = ConfigDict(from_attributes=True)


class NoteListItem(BaseModel):
    id: int
    title: str
    content: str
    summary: str | None = None
    is_favorite: bool
    created_at: datetime
    updated_at: datetime
    last_viewed_at: datetime | None = None
    tags: list[TagRead] = []

    model_config = ConfigDict(from_attributes=True)
