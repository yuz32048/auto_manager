from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FileRead(BaseModel):
    id: int
    note_id: int | None = None
    original_name: str
    stored_name: str
    file_path: str
    file_type: str
    file_size: int
    parsed_text: str | None = None
    analysis_status: str = "未分析"
    analysis_result: str | None = None
    is_favorite: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
