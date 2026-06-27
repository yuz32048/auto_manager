from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TagBase(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    color: str = "#64748b"


class TagCreate(TagBase):
    pass


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    color: str | None = None


class TagRead(TagBase):
    id: int
    created_at: datetime
    note_count: int = 0

    model_config = ConfigDict(from_attributes=True)
