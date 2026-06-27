from datetime import datetime

from pydantic import BaseModel, ConfigDict


class PaperRead(BaseModel):
    id: int
    file_id: int
    title: str | None = None
    authors: str | None = None
    abstract: str | None = None
    parsed_text: str | None = None
    analysis_markdown: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaperCompareRequest(BaseModel):
    title: str = "Paper Comparison"
    paper_ids: list[int]


class PaperTaskRead(BaseModel):
    id: int
    title: str
    paper_ids: str
    result_markdown: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
