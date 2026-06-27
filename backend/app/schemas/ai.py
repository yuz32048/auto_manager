from pydantic import BaseModel


class AITextRequest(BaseModel):
    content: str


class AITextResponse(BaseModel):
    result: str
