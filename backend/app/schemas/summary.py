from pydantic import BaseModel


class SummaryTarget(BaseModel):
    type: str
    id: int


class GenerateSummaryRequest(BaseModel):
    targets: list[SummaryTarget]


class GenerateSummaryResponse(BaseModel):
    result: str
