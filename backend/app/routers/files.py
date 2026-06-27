import base64
import hashlib
import hmac
import json
import logging
import mimetypes
import shutil
from html import escape
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.note import Note
from app.schemas.file import FileRead
from app.services.content_analysis import analyze_file_content
from app.services.file_parser import parse_file_text
from app.services.libreoffice_service import LibreOfficeError, convert_file

router = APIRouter(prefix="/files", tags=["files"])
settings = get_settings()
logger = logging.getLogger(__name__)

WORD_EXTENSIONS = {".doc", ".docx", ".odt", ".rtf"}
EXCEL_EXTENSIONS = {".xls", ".xlsx", ".xlsm", ".csv", ".ods"}
PRESENTATION_EXTENSIONS = {".ppt", ".pptx", ".odp"}
OFFICE_EXTENSIONS = WORD_EXTENSIONS | EXCEL_EXTENSIONS | PRESENTATION_EXTENSIONS
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
TEXT_EXTENSIONS = {".txt", ".md", ".json", ".log"}


@router.get("", response_model=list[FileRead])
def list_files(favorite: bool | None = None, db: Session = Depends(get_db)) -> list[UploadedFile]:
    query = db.query(UploadedFile)
    if favorite is not None:
        query = query.filter(UploadedFile.is_favorite == favorite)
    return query.order_by(UploadedFile.created_at.desc()).all()


@router.post("/upload", response_model=FileRead, status_code=status.HTTP_201_CREATED)
async def upload_file(
    upload: UploadFile = File(...),
    note_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
) -> UploadedFile:
    if note_id is not None and not db.get(Note, note_id):
        raise HTTPException(status_code=404, detail="Note not found")

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    original_name = upload.filename or "uploaded-file"
    suffix = Path(original_name).suffix.lower()
    stored_name = f"{uuid4().hex}{suffix}"
    target = settings.upload_dir / stored_name
    content = await upload.read()
    target.write_bytes(content)

    try:
        parsed_text = parse_file_text(target, upload.content_type or "")
    except Exception as exc:
        parsed_text = f"解析失败：{exc}"

    item = UploadedFile(
        note_id=note_id,
        original_name=original_name,
        stored_name=stored_name,
        file_path=str(target),
        file_type=upload.content_type or suffix.lstrip(".") or "unknown",
        file_size=len(content),
        parsed_text=parsed_text,
    )
    db.add(item)
    analyze_file_content(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/{file_id}", response_model=FileRead)
def get_file(file_id: int, db: Session = Depends(get_db)) -> UploadedFile:
    item = db.get(UploadedFile, file_id)
    if not item:
        raise HTTPException(status_code=404, detail="File not found")
    return item


@router.post("/{file_id}/favorite", response_model=FileRead)
def toggle_file_favorite(file_id: int, db: Session = Depends(get_db)) -> UploadedFile:
    item = db.get(UploadedFile, file_id)
    if not item:
        raise HTTPException(status_code=404, detail="文件不存在")
    item.is_favorite = not item.is_favorite
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(file_id: int, db: Session = Depends(get_db)) -> None:
    item = db.get(UploadedFile, file_id)
    if not item:
        raise HTTPException(status_code=404, detail="File not found")
    path = _file_storage_path(item)
    cache_dir = _preview_cache_dir(file_id)
    db.delete(item)
    db.commit()
    for target in [path, cache_dir]:
        try:
            if target.is_dir():
                shutil.rmtree(target, ignore_errors=True)
            elif target.exists():
                target.unlink()
        except Exception as exc:
            logger.warning("删除文件资源失败：%s %s", target, exc)


@router.get("/{file_id}/preview")
def preview_file(file_id: int, db: Session = Depends(get_db)) -> Response:
    item = _get_existing_file(db, file_id)
    path = _file_storage_path(item)
    suffix = path.suffix.lower()

    if suffix == ".pdf" or item.file_type == "application/pdf":
        return FileResponse(path, media_type="application/pdf", filename=item.original_name, content_disposition_type="inline")
    if item.file_type.startswith("image/") or suffix in IMAGE_EXTENSIONS:
        return FileResponse(path, media_type=item.file_type or "application/octet-stream", filename=item.original_name, content_disposition_type="inline")
    converted = _converted_pdf_path(item)
    if converted and converted.exists():
        return FileResponse(converted, media_type="application/pdf", filename=f"{path.stem}.pdf", content_disposition_type="inline")
    if suffix in TEXT_EXTENSIONS | {".csv"}:
        return Response(path.read_text(encoding="utf-8", errors="ignore"), media_type="text/plain; charset=utf-8")
    raise HTTPException(status_code=415, detail="该文件类型暂不支持预览流")


@router.get("/{file_id}/preview-content")
def preview_file_content(file_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    item = _get_existing_file(db, file_id)
    path = _file_storage_path(item)
    suffix = path.suffix.lower()

    if suffix in OFFICE_EXTENSIONS:
        payload = _preview_payload("onlyoffice", config_url=f"/api/files/{item.id}/onlyoffice-config")
        converted = _ensure_converted_pdf(item)
        if converted:
            payload["fallback_preview_url"] = f"/api/files/{item.id}/preview"
            payload["message"] = "如果 ONLYOFFICE 预览失败，可使用 PDF 兜底预览。"
        else:
            payload["message"] = "ONLYOFFICE 预览失败时需要 LibreOffice 生成 PDF 兜底；当前环境暂不可用。"
        return payload
    if suffix == ".pdf" or item.file_type == "application/pdf":
        return _preview_payload("pdf", preview_url=f"/api/files/{item.id}/preview")
    if item.file_type.startswith("image/") or suffix in IMAGE_EXTENSIONS:
        return _preview_payload("image", preview_url=f"/api/files/{item.id}/preview")
    if suffix == ".md":
        return _preview_payload("markdown", text_content=path.read_text(encoding="utf-8", errors="ignore"))
    if suffix in {".txt", ".json", ".log"} or item.file_type.startswith("text/"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if suffix == ".json":
            text = _format_json(text)
        return _preview_payload("text", text_content=text)
    if suffix == ".csv":
        rows = _read_csv_preview(path)
        return _preview_payload("table", sheets=[{"name": "CSV", "rows": rows}], truncated=len(rows) >= 101)
    if suffix in {".xlsx", ".xlsm"}:
        return _read_excel_preview(path)
    return _preview_payload("unsupported", message="当前格式暂不支持在线预览，请下载后查看。")


@router.get("/{file_id}/onlyoffice-config")
def onlyoffice_config(file_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    item = _get_existing_file(db, file_id)
    path = _file_storage_path(item)
    suffix = path.suffix.lower().lstrip(".")
    if f".{suffix}" not in OFFICE_EXTENSIONS and suffix != "pdf":
        raise HTTPException(status_code=400, detail="该文件类型不适合使用 ONLYOFFICE 预览")

    download_url = _public_download_url(item.id)
    version_seed = f"onlyoffice-preview-v2:{item.id}:{item.file_size}:{item.created_at.isoformat()}:{path.stat().st_mtime}:{download_url}"
    config: dict[str, object] = {
        "document": {
            "fileType": suffix,
            "key": hashlib.sha256(version_seed.encode("utf-8")).hexdigest()[:32],
            "title": item.original_name,
            "url": download_url,
            "permissions": {
                "edit": False,
                "download": True,
                "print": True,
            },
        },
        "editorConfig": {
            "mode": "view",
            "lang": "zh-CN",
            "user": {"id": "guest", "name": "访客"},
            "customization": {"compactToolbar": True},
        },
        "type": "desktop",
    }
    token = _sign_onlyoffice_config(config)
    if token:
        config["token"] = token
    return {
        "server_url": settings.onlyoffice_server_url,
        "api_url": f"{settings.onlyoffice_server_url}/web-apps/apps/api/documents/api.js",
        "config": config,
    }


@router.api_route("/{file_id}/download", methods=["GET", "HEAD"])
def download_file(file_id: int, db: Session = Depends(get_db)) -> FileResponse:
    item = _get_existing_file(db, file_id)
    path = _file_storage_path(item)
    media_type = _guess_media_type(path, item.file_type)
    return FileResponse(path, media_type=media_type, filename=item.original_name)


def _public_download_url(file_id: int) -> str:
    base = settings.backend_public_url.rstrip("/")
    api_prefix = settings.api_prefix.strip("/")
    if base.endswith(f"/{api_prefix}"):
        return f"{base}/files/{file_id}/download"
    return f"{base}/{api_prefix}/files/{file_id}/download"


def _guess_media_type(path: Path, stored_type: str | None) -> str:
    if stored_type and stored_type not in {"unknown", "application/octet-stream"}:
        return stored_type
    guessed, _ = mimetypes.guess_type(path.name)
    return guessed or "application/octet-stream"


def _get_existing_file(db: Session, file_id: int) -> UploadedFile:
    item = db.get(UploadedFile, file_id)
    if not item:
        raise HTTPException(status_code=404, detail="File not found")
    if not _file_storage_path(item).exists():
        raise HTTPException(status_code=404, detail="File content not found")
    return item


def _file_storage_path(item: UploadedFile) -> Path:
    path = Path(item.file_path)
    if path.exists():
        return path
    fallback = settings.upload_dir / item.stored_name
    if fallback.exists():
        return fallback
    normalized = Path(str(item.file_path).replace("\\", "/"))
    if normalized.exists():
        return normalized
    return path


def _preview_payload(preview_type: str, **kwargs: object) -> dict[str, object]:
    return {"kind": preview_type, "preview_type": preview_type, **kwargs}


def _preview_cache_dir(file_id: int) -> Path:
    target = settings.export_dir / "preview_cache" / str(file_id)
    target.mkdir(parents=True, exist_ok=True)
    return target


def _converted_pdf_path(item: UploadedFile) -> Path | None:
    target = _preview_cache_dir(item.id) / f"{Path(item.original_name).stem}.pdf"
    return target if target.exists() else None


def _ensure_converted_pdf(item: UploadedFile) -> Path | None:
    cached = _converted_pdf_path(item)
    if cached:
        return cached
    output_dir = _preview_cache_dir(item.id)
    try:
        return convert_file(_file_storage_path(item), "pdf", output_dir, timeout=90)
    except LibreOfficeError as exc:
        logger.warning("LibreOffice 转换失败：%s", exc)
        return None


def _format_json(text: str) -> str:
    try:
        return json.dumps(json.loads(text), ensure_ascii=False, indent=2)
    except Exception:
        return text


def _read_csv_preview(path: Path) -> list[list[str]]:
    import csv

    rows: list[list[str]] = []
    with path.open("r", encoding="utf-8", errors="ignore", newline="") as handle:
        reader = csv.reader(handle)
        for index, row in enumerate(reader):
            if index >= 101:
                break
            rows.append([str(cell) for cell in row])
    return rows


def _read_excel_preview(path: Path) -> dict[str, object]:
    try:
        from openpyxl import load_workbook
    except Exception:
        return _preview_payload("unsupported", message="当前环境缺少 Excel 解析依赖，请下载后查看。")
    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    sheet = workbook.worksheets[0]
    rows: list[list[str]] = []
    for index, row in enumerate(sheet.iter_rows(values_only=True)):
        if index >= 101:
            break
        rows.append(["" if cell is None else str(cell) for cell in row])
    return _preview_payload("table", sheets=[{"name": sheet.title, "rows": rows}], truncated=sheet.max_row > 100)


def _read_docx_html(path: Path) -> str:
    from docx import Document

    document = Document(str(path))
    parts: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(f"<p>{escape(text)}</p>")
    for table in document.tables:
        parts.append("<table>")
        for row in table.rows[:100]:
            parts.append("<tr>")
            for cell in row.cells:
                parts.append(f"<td>{escape(cell.text.strip())}</td>")
            parts.append("</tr>")
        parts.append("</table>")
    return "\n".join(parts) or "<p>该 Word 文档没有可预览文本。</p>"


def _sign_onlyoffice_config(config: dict[str, object]) -> str | None:
    if not settings.jwt_enabled or not settings.onlyoffice_jwt_secret:
        return None
    header = {"alg": "HS256", "typ": "JWT"}
    header_part = _base64url(json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    payload_part = _base64url(json.dumps(config, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    signing_input = f"{header_part}.{payload_part}".encode("utf-8")
    signature = hmac.new(settings.onlyoffice_jwt_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_part}.{payload_part}.{_base64url(signature)}"


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")
