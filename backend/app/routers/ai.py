from fastapi import APIRouter

from app.schemas.ai import AITextRequest, AITextResponse
from app.services.paper_service import generate_tags, generate_title, polish_content, summarize_note

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status")
def ai_status() -> dict[str, str]:
    return {"provider": "mock", "status": "ready"}


@router.post("/summarize", response_model=AITextResponse)
def summarize(payload: AITextRequest) -> AITextResponse:
    return AITextResponse(result=summarize_note(payload.content))


@router.post("/generate-title", response_model=AITextResponse)
def title(payload: AITextRequest) -> AITextResponse:
    return AITextResponse(result=generate_title(payload.content))


@router.post("/generate-tags", response_model=AITextResponse)
def tags(payload: AITextRequest) -> AITextResponse:
    return AITextResponse(result=generate_tags(payload.content))


@router.post("/polish", response_model=AITextResponse)
def polish(payload: AITextRequest) -> AITextResponse:
    return AITextResponse(result=polish_content(payload.content))
