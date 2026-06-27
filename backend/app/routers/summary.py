import re
from io import BytesIO
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.note import Note
from app.models.tag import Tag
from app.schemas.summary import GenerateSummaryRequest, GenerateSummaryResponse
from app.services.content_analysis import summarize_targets

router = APIRouter(prefix="/summary", tags=["summary"])
settings = get_settings()


class SummaryExportRequest(BaseModel):
    result: str
    title: str = "内容分析结果"
    save_to_library: bool = False


@router.get("/targets")
def list_summary_targets(
    q: str = "",
    type: str = "all",
    page: int = 1,
    pageSize: int = 10,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    keyword = q.strip()
    like = f"%{keyword}%"
    safe_page = max(page, 1)
    safe_page_size = min(max(pageSize, 1), 100)
    items: list[dict[str, object]] = []

    if type in {"all", "note"}:
        note_query = db.query(Note).options(joinedload(Note.tags))
        if keyword:
            note_query = note_query.outerjoin(Note.tags).filter(or_(Note.title.like(like), Note.content.like(like), Tag.name.like(like))).distinct()
        for note in note_query.order_by(Note.updated_at.desc()).all():
            items.append(
                {
                    "type": "note",
                    "id": note.id,
                    "title": note.title,
                    "description": note.content[:160],
                    "time": note.updated_at,
                    "analysis_status": note.analysis_status,
                }
            )

    if type in {"all", "file"}:
        file_query = db.query(UploadedFile)
        if keyword:
            file_query = file_query.filter(
                or_(
                    UploadedFile.original_name.like(like),
                    UploadedFile.file_type.like(like),
                    UploadedFile.parsed_text.like(like),
                )
            )
        for item in file_query.order_by(UploadedFile.created_at.desc()).all():
            items.append(
                {
                    "type": "file",
                    "id": item.id,
                    "title": item.original_name,
                    "description": (item.parsed_text or item.file_type or "")[:160],
                    "time": item.created_at,
                    "analysis_status": item.analysis_status,
                }
            )

    items.sort(key=lambda item: str(item["time"]), reverse=True)
    total = len(items)
    start = (safe_page - 1) * safe_page_size
    end = start + safe_page_size
    return {
        "items": items[start:end],
        "total": total,
        "page": safe_page,
        "pageSize": safe_page_size,
        "totalPages": (total + safe_page_size - 1) // safe_page_size,
    }


@router.post("/generate", response_model=GenerateSummaryResponse)
def generate_summary(payload: GenerateSummaryRequest, db: Session = Depends(get_db)) -> GenerateSummaryResponse:
    if not payload.targets:
        raise HTTPException(status_code=400, detail="请选择需要总结的对象")
    items: list[tuple[str, str, str]] = []
    selected_objects: list[Note | UploadedFile] = []
    for target in payload.targets:
        if target.type == "note":
            note = db.query(Note).options(joinedload(Note.tags)).filter(Note.id == target.id).first()
            if not note:
                raise HTTPException(status_code=404, detail=f"笔记 {target.id} 不存在")
            tag_text = "、".join(tag.name for tag in note.tags)
            items.append(("笔记", note.title, f"标签：{tag_text}\n{note.content}"))
            selected_objects.append(note)
        elif target.type == "file":
            item = db.get(UploadedFile, target.id)
            if not item:
                raise HTTPException(status_code=404, detail=f"文件 {target.id} 不存在")
            source = item.parsed_text or f"文件名：{item.original_name}\n文件类型：{item.file_type}"
            items.append(("文件", item.original_name, source))
            selected_objects.append(item)
        else:
            raise HTTPException(status_code=400, detail=f"不支持的对象类型：{target.type}")

    result = summarize_targets(items)
    if len(selected_objects) == 1:
        selected_objects[0].analysis_result = result
        selected_objects[0].analysis_status = "已完成"
        db.commit()
    return GenerateSummaryResponse(result=result)


@router.post("/export", response_model=None)
def export_summary_result(payload: SummaryExportRequest, db: Session = Depends(get_db)):
    content = payload.result.strip()
    if not content:
        raise HTTPException(status_code=400, detail="没有可导出的分析结果")
    title = payload.title.strip() or "内容分析结果"
    data = _summary_docx_bytes(title, content)
    filename = f"{_safe_filename(title)}.docx"

    if payload.save_to_library:
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid4().hex}.docx"
        target = settings.upload_dir / stored_name
        target.write_bytes(data)
        item = UploadedFile(
            original_name=filename,
            stored_name=stored_name,
            file_path=str(target),
            file_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            file_size=len(data),
            parsed_text=content,
            analysis_status="已完成",
            analysis_result=content,
        )
        db.add(item)
        db.commit()
        db.refresh(item)
        return {"saved": True, "file_id": item.id, "filename": filename}

    safe_ascii_name = f"{_ascii_filename(title)}.docx"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_ascii_name}"'},
    )


def _summary_docx_bytes(title: str, markdown_text: str) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    document = Document()
    styles = document.styles
    styles["Normal"].font.name = "Microsoft YaHei"
    styles["Normal"].font.size = Pt(10.5)

    heading = document.add_heading(title, level=0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for line in markdown_text.splitlines():
        raw = line.rstrip()
        text = raw.strip()
        if not text:
            document.add_paragraph("")
        elif text.startswith("### "):
            document.add_heading(_plain_markdown(text[4:]), level=3)
        elif text.startswith("## "):
            document.add_heading(_plain_markdown(text[3:]), level=2)
        elif text.startswith("# "):
            document.add_heading(_plain_markdown(text[2:]), level=1)
        elif text.startswith("- "):
            paragraph = document.add_paragraph(style="List Bullet")
            _add_markdown_runs(paragraph, text[2:])
        elif re.match(r"^\d+[.)]\s+", text):
            paragraph = document.add_paragraph(style="List Number")
            _add_markdown_runs(paragraph, re.sub(r"^\d+[.)]\s+", "", text))
        elif text.startswith(">"):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.left_indent = Pt(18)
            _add_markdown_runs(paragraph, text.lstrip("> "))
        else:
            paragraph = document.add_paragraph()
            _add_markdown_runs(paragraph, text)

    for section in document.sections:
        section.top_margin = Pt(54)
        section.bottom_margin = Pt(54)
        section.left_margin = Pt(54)
        section.right_margin = Pt(54)

    for paragraph in document.paragraphs:
        for run in paragraph.runs:
            run.font.color.rgb = RGBColor(31, 41, 55)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _add_markdown_runs(paragraph, text: str) -> None:
    pattern = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            paragraph.add_run(text[position : match.start()])
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("*") and token.endswith("*"):
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
        else:
            link = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", token)
            paragraph.add_run(link.group(1) if link else token)
        position = match.end()
    if position < len(text):
        paragraph.add_run(text[position:])


def _plain_markdown(text: str) -> str:
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text


def _safe_filename(name: str) -> str:
    cleaned = "".join("_" if char in '\\/:*?"<>|' else char for char in name).strip()
    return cleaned[:80] or "内容分析结果"


def _ascii_filename(name: str) -> str:
    cleaned = "".join(char if char.isascii() and char not in '\\/:*?"<>|' else "_" for char in name).strip("_")
    return cleaned[:80] or "content-analysis"
