import csv
import re
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.note import Note
from app.models.tag import Tag
from app.services.libreoffice_service import LibreOfficeError, convert_file as convert_with_libreoffice

router = APIRouter(prefix="/export", tags=["export"])

WORD_EXTENSIONS = {".doc", ".docx", ".odt", ".rtf"}
EXCEL_EXTENSIONS = {".xls", ".xlsx", ".xlsm", ".csv", ".ods"}
PRESENTATION_EXTENSIONS = {".ppt", ".pptx", ".odp"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
TEXT_EXTENSIONS = {".txt", ".md", ".json", ".log"}


class ExportTarget(BaseModel):
    type: str
    id: int


class ExportRequest(BaseModel):
    targets: list[ExportTarget]
    mode: str = "zip"
    format: str = "pdf"
    output_name: str | None = None


@router.get("/status")
def export_status() -> dict[str, str]:
    return {"status": "ready"}


@router.get("/targets")
def list_export_targets(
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
        query = db.query(Note).options(joinedload(Note.tags))
        if keyword:
            query = query.outerjoin(Note.tags).filter(or_(Note.title.like(like), Note.content.like(like), Tag.name.like(like))).distinct()
        for note in query.order_by(Note.updated_at.desc()).all():
            items.append(
                {
                    "type": "note",
                    "id": note.id,
                    "title": note.title,
                    "description": note.content[:160],
                    "time": note.updated_at,
                    "export_formats": ["md", "txt", "pdf", "docx"],
                }
            )

    if type in {"all", "file"}:
        query = db.query(UploadedFile)
        if keyword:
            query = query.filter(or_(UploadedFile.original_name.like(like), UploadedFile.file_type.like(like), UploadedFile.parsed_text.like(like)))
        for item in query.order_by(UploadedFile.created_at.desc()).all():
            items.append(
                {
                    "type": "file",
                    "id": item.id,
                    "title": item.original_name,
                    "description": (item.parsed_text or item.file_type or "")[:160],
                    "time": item.created_at,
                    "export_formats": _file_export_formats(item),
                }
            )

    items.sort(key=lambda item: str(item["time"]), reverse=True)
    total = len(items)
    start = (safe_page - 1) * safe_page_size
    return {
        "items": items[start : start + safe_page_size],
        "total": total,
        "page": safe_page,
        "pageSize": safe_page_size,
        "totalPages": (total + safe_page_size - 1) // safe_page_size,
    }


@router.get("/options")
def export_options(targets: str = "", db: Session = Depends(get_db)) -> dict[str, object]:
    selected = _parse_targets(targets)
    if not selected:
        return {"formats": [], "unsupported": [], "recommendMode": "format"}
    formats_by_target = [_target_formats(target, db) for target in selected]
    common = sorted(set.intersection(*(set(formats) for formats in formats_by_target))) if formats_by_target else []
    return {"formats": common, "unsupported": [], "recommendMode": "zip" if len(selected) > 1 else "format"}


@router.post("")
def export_selected(payload: ExportRequest, db: Session = Depends(get_db)) -> Response:
    if not payload.targets:
        raise HTTPException(status_code=400, detail="请选择需要导出的对象")
    if payload.mode not in {"format", "zip"}:
        raise HTTPException(status_code=400, detail="导出方式只支持指定格式导出或压缩导出")

    requested_format = payload.format.lower()
    if requested_format == "original":
        raise HTTPException(status_code=400, detail="已取消原格式导出，请选择具体导出格式")
    _validate_export_request(payload.targets, requested_format, db)

    output_name = _safe_filename(payload.output_name or "导出文件")
    if len(payload.targets) == 1 and payload.mode == "format":
        path, media_type, filename = _materialize_target(payload.targets[0], requested_format, db)
        filename = f"{output_name}{Path(filename).suffix}"
        return FileResponse(path, media_type=media_type, filename=filename)

    buffer = BytesIO()
    used_names: set[str] = set()
    failed: list[str] = []
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        with TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            for target in payload.targets:
                try:
                    path, _, filename = _materialize_target(target, requested_format, db, tmp_root)
                    archive.write(path, _dedupe_name(filename, used_names))
                except HTTPException as exc:
                    failed.append(f"{_target_label(target, db)}：{exc.detail}")
    if failed:
        raise HTTPException(status_code=400, detail=f"以下文件转换失败：{'；'.join(failed)}")
    return Response(content=buffer.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{output_name}.zip"'})


@router.get("/all")
def export_all(db: Session = Depends(get_db)) -> Response:
    targets = [ExportTarget(type="note", id=note.id) for note in db.query(Note).all()]
    return export_selected(ExportRequest(targets=targets, mode="zip", format="md", output_name="全部笔记"), db)


def _parse_targets(value: str) -> list[ExportTarget]:
    targets: list[ExportTarget] = []
    for part in [item.strip() for item in value.split(",") if item.strip()]:
        if ":" not in part:
            continue
        target_type, target_id = part.split(":", 1)
        if target_type in {"note", "file"} and target_id.isdigit():
            targets.append(ExportTarget(type=target_type, id=int(target_id)))
    return targets


def _target_formats(target: ExportTarget, db: Session) -> list[str]:
    if target.type == "note":
        if not db.get(Note, target.id):
            raise HTTPException(status_code=404, detail=f"笔记 {target.id} 不存在")
        return ["md", "txt", "pdf", "docx"]
    item = db.get(UploadedFile, target.id)
    if not item:
        raise HTTPException(status_code=404, detail=f"文件 {target.id} 不存在")
    return _file_export_formats(item)


def _file_export_formats(item: UploadedFile) -> list[str]:
    suffix = Path(item.original_name).suffix.lower()
    if suffix in WORD_EXTENSIONS:
        return ["pdf", "docx", "txt"]
    if suffix in EXCEL_EXTENSIONS:
        return ["pdf", "xlsx", "csv"]
    if suffix in PRESENTATION_EXTENSIONS:
        return ["pdf", "pptx"]
    if suffix == ".pdf":
        return ["txt"]
    if suffix in IMAGE_EXTENSIONS:
        return ["png", "jpg", "pdf"]
    if suffix in TEXT_EXTENSIONS:
        return ["md", "txt", "pdf", "docx"]
    return []


def _validate_export_request(targets: list[ExportTarget], requested_format: str, db: Session) -> None:
    unsupported = [_target_label(target, db) for target in targets if requested_format not in _target_formats(target, db)]
    if unsupported:
        raise HTTPException(status_code=400, detail=f"以下对象不支持导出为 {requested_format}：{', '.join(unsupported)}")


def _target_label(target: ExportTarget, db: Session) -> str:
    if target.type == "note":
        note = db.get(Note, target.id)
        return note.title if note else f"笔记 {target.id}"
    item = db.get(UploadedFile, target.id)
    return item.original_name if item else f"文件 {target.id}"


def _materialize_target(target: ExportTarget, requested_format: str, db: Session, tmp_root: Path | None = None) -> tuple[Path, str, str]:
    tmp_root = tmp_root or Path("exports")
    tmp_root.mkdir(parents=True, exist_ok=True)
    if target.type == "note":
        note = db.get(Note, target.id)
        if not note:
            raise HTTPException(status_code=404, detail=f"笔记 {target.id} 不存在")
        content, media_type, suffix = _render_note(note, requested_format, db)
        path = tmp_root / f"{_safe_filename(note.title or f'note-{note.id}')}.{suffix}"
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path, media_type, path.name

    item = db.get(UploadedFile, target.id)
    if not item:
        raise HTTPException(status_code=404, detail=f"文件 {target.id} 不存在")
    return _convert_file(item, requested_format, tmp_root, db)


def _convert_file(item: UploadedFile, fmt: str, tmp_root: Path, db: Session) -> tuple[Path, str, str]:
    source = _file_source_path(item)
    suffix = source.suffix.lower()
    name = _safe_filename(source.stem)
    if fmt == "txt":
        text = _extract_text(item, source)
        output = tmp_root / f"{name}.txt"
        output.write_text(_strip_markdown(text), encoding="utf-8")
        return output, "text/plain; charset=utf-8", output.name
    if fmt == "md" and suffix in TEXT_EXTENSIONS:
        output = tmp_root / f"{name}.md"
        output.write_text(source.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
        return output, "text/markdown; charset=utf-8", output.name
    if fmt == "csv" and suffix in EXCEL_EXTENSIONS:
        if suffix == ".csv":
            return source, "text/csv; charset=utf-8", item.original_name
        if suffix not in {".xlsx", ".xlsm"}:
            output = _libreoffice_convert(source, fmt, tmp_root)
            return output, "text/csv; charset=utf-8", output.name
        output = tmp_root / f"{name}.csv"
        _excel_to_csv(source, output)
        return output, "text/csv; charset=utf-8", output.name
    if fmt in {"png", "jpg"} and suffix in IMAGE_EXTENSIONS:
        output = tmp_root / f"{name}.{fmt}"
        _convert_image(source, output, fmt)
        return output, f"image/{'jpeg' if fmt == 'jpg' else fmt}", output.name
    if suffix in TEXT_EXTENSIONS and fmt in {"pdf", "docx"}:
        content = source.read_text(encoding="utf-8", errors="ignore")
        content_bytes, media_type, final_suffix = _render_text(name, content, fmt, db)
        output = tmp_root / f"{name}.{final_suffix}"
        output.write_bytes(content_bytes if isinstance(content_bytes, bytes) else content_bytes.encode("utf-8"))
        return output, media_type, output.name
    if fmt == "pdf" and suffix in IMAGE_EXTENSIONS:
        output = tmp_root / f"{name}.pdf"
        _image_to_pdf(source, output)
        return output, "application/pdf", output.name
    if fmt in {"pdf", "docx", "xlsx", "pptx"} and suffix in WORD_EXTENSIONS | EXCEL_EXTENSIONS | PRESENTATION_EXTENSIONS:
        output = _libreoffice_convert(source, fmt, tmp_root)
        return output, _media_type_for(fmt), output.name
    raise HTTPException(status_code=400, detail=f"{item.original_name} 暂不支持导出为 {fmt}")


def _render_note(note: Note, fmt: str, db: Session) -> tuple[bytes | str, str, str]:
    markdown = f"# {note.title}\n\n{note.content}\n"
    if fmt == "md":
        return markdown, "text/markdown; charset=utf-8", "md"
    if fmt == "txt":
        return _strip_markdown(markdown), "text/plain; charset=utf-8", "txt"
    return _render_text(note.title, note.content, fmt, db)


def _render_text(title: str, content: str, fmt: str, db: Session) -> tuple[bytes | str, str, str]:
    if fmt == "txt":
        return _strip_markdown(content), "text/plain; charset=utf-8", "txt"
    if fmt == "docx":
        return _docx_bytes(title, content, db), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"
    if fmt == "pdf":
        with TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            source = tmp_root / f"{_safe_filename(title)}.docx"
            source.write_bytes(_docx_bytes(title, content, db))
            output = _libreoffice_convert(source, "pdf", tmp_root)
            return output.read_bytes(), "application/pdf", "pdf"
    raise HTTPException(status_code=400, detail="不支持的导出格式")


def _docx_bytes(title: str, content: str, db: Session) -> bytes:
    from docx import Document
    from docx.shared import Inches

    document = Document()
    document.add_heading(title, level=1)
    lines = content.splitlines()
    index = 0
    while index < len(lines):
        text = lines[index].strip()
        if not text:
            document.add_paragraph("")
            index += 1
            continue
        if text.startswith("```"):
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            if index < len(lines):
                index += 1
            paragraph = document.add_paragraph()
            run = paragraph.add_run("\n".join(code_lines))
            run.font.name = "Consolas"
            continue
        if _is_table_start(lines, index):
            headers = _split_table_row(lines[index])
            rows: list[list[str]] = []
            index += 2
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                rows.append(_split_table_row(lines[index]))
                index += 1
            table = document.add_table(rows=1, cols=len(headers))
            table.style = "Table Grid"
            for cell, value in zip(table.rows[0].cells, headers):
                cell.text = _plain_markdown(value)
            for row in rows:
                cells = table.add_row().cells
                for cell, value in zip(cells, row):
                    cell.text = _plain_markdown(value)
            continue
        if text.startswith("### "):
            document.add_heading(_plain_markdown(text[4:]), level=3)
        elif text.startswith("## "):
            document.add_heading(_plain_markdown(text[3:]), level=2)
        elif text.startswith("# "):
            document.add_heading(_plain_markdown(text[2:]), level=1)
        elif re.match(r"^[-*+]\s+", text):
            paragraph = document.add_paragraph(style="List Bullet")
            _add_markdown_runs(paragraph, re.sub(r"^[-*+]\s+", "", text), db, Inches)
        elif re.match(r"^\d+[.)]\s+", text):
            paragraph = document.add_paragraph(style="List Number")
            _add_markdown_runs(paragraph, re.sub(r"^\d+[.)]\s+", "", text), db, Inches)
        elif text.startswith(">"):
            paragraph = document.add_paragraph()
            _add_markdown_runs(paragraph, text.lstrip("> "), db, Inches)
        else:
            paragraph = document.add_paragraph()
            _add_markdown_runs(paragraph, text, db, Inches)
        index += 1
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _add_markdown_runs(paragraph, text: str, db: Session, inches_factory) -> None:
    pattern = re.compile(r"(!\[[^\]]*\]\([^)]+\)|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            paragraph.add_run(text[position : match.start()])
        token = match.group(0)
        if token.startswith("!["):
            image = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", token)
            image_path = _resolve_image_path(image.group(2), db) if image else None
            if image_path and image_path.exists():
                try:
                    paragraph.add_run().add_picture(str(image_path), width=inches_factory(5.6))
                except Exception:
                    paragraph.add_run(image.group(1) if image else token)
            else:
                paragraph.add_run(image.group(1) if image else token)
        elif token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("*") and token.endswith("*"):
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
        else:
            link = re.match(r"^\[([^\]]+)\]\([^)]+\)$", token)
            paragraph.add_run(link.group(1) if link else token)
        position = match.end()
    if position < len(text):
        paragraph.add_run(text[position:])


def _resolve_image_path(src: str, db: Session) -> Path | None:
    parsed = urlparse(src)
    path_text = parsed.path if parsed.scheme else src
    match = re.search(r"/api/files/(\d+)/(?:preview|download)", path_text)
    if match:
        item = db.get(UploadedFile, int(match.group(1)))
        if item and (item.file_type.startswith("image/") or Path(item.original_name).suffix.lower() in IMAGE_EXTENSIONS):
            return _file_source_path(item)
    direct = Path(path_text.lstrip("/"))
    if direct.exists():
        return direct
    return None


def _is_table_start(lines: list[str], index: int) -> bool:
    return (
        "|" in lines[index]
        and index + 1 < len(lines)
        and re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", lines[index + 1]) is not None
    )


def _split_table_row(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def _plain_markdown(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.strip()


def _extract_text(item: UploadedFile, source: Path) -> str:
    if item.parsed_text:
        return item.parsed_text
    if source.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(source))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if source.suffix.lower() in TEXT_EXTENSIONS:
        return source.read_text(encoding="utf-8", errors="ignore")
    raise HTTPException(status_code=400, detail=f"{item.original_name} 无法提取文本")


def _excel_to_csv(source: Path, output: Path) -> None:
    from openpyxl import load_workbook

    workbook = load_workbook(filename=str(source), read_only=True, data_only=True)
    sheet = workbook.worksheets[0]
    with output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        for row in sheet.iter_rows(values_only=True):
            writer.writerow(["" if value is None else value for value in row])


def _convert_image(source: Path, output: Path, fmt: str) -> None:
    try:
        from PIL import Image
    except Exception as exc:
        raise HTTPException(status_code=400, detail="当前环境缺少 Pillow，无法转换图片格式") from exc
    with Image.open(source) as image:
        image.convert("RGB").save(output, "JPEG" if fmt == "jpg" else "PNG")


def _image_to_pdf(source: Path, output: Path) -> None:
    try:
        from PIL import Image
    except Exception as exc:
        raise HTTPException(status_code=400, detail="当前环境缺少 Pillow，无法将图片导出为 PDF") from exc
    with Image.open(source) as image:
        image.convert("RGB").save(output, "PDF")


def _libreoffice_convert(source: Path, fmt: str, output_dir: Path) -> Path:
    try:
        return convert_with_libreoffice(source, fmt, output_dir, timeout=90)
    except LibreOfficeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _media_type_for(fmt: str) -> str:
    return {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    }.get(fmt, "application/octet-stream")


def _strip_markdown(text: str) -> str:
    text = re.sub(r"^```[^\r\n]*\r?\n?", "", text, flags=re.MULTILINE)
    text = re.sub(r"^```\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^>\s?", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", "", text, flags=re.MULTILINE)
    return _plain_markdown(text)


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", name).strip()
    return cleaned[:80] or "export"


def _dedupe_name(filename: str, used: set[str]) -> str:
    path = Path(filename)
    candidate = filename
    index = 1
    while candidate in used:
        candidate = f"{path.stem}-{index}{path.suffix}"
        index += 1
    used.add(candidate)
    return candidate


def _file_source_path(item: UploadedFile) -> Path:
    path = Path(item.file_path)
    if path.exists():
        return path
    fallback = Path("uploads") / item.stored_name
    if fallback.exists():
        return fallback
    normalized = Path(str(item.file_path).replace("\\", "/"))
    if normalized.exists():
        return normalized
    raise HTTPException(status_code=404, detail=f"{item.original_name} 的物理文件不存在")
