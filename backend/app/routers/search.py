from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.note import Note
from app.models.tag import Tag

router = APIRouter(prefix="/search", tags=["search"])


@router.get("")
def search(q: str = "", db: Session = Depends(get_db)) -> dict[str, object]:
    keyword = q.strip()
    if not keyword:
        return {"query": q, "notes": [], "files": []}
    like = f"%{keyword}%"
    notes = (
        db.query(Note)
        .options(joinedload(Note.tags))
        .outerjoin(Note.tags)
        .filter(or_(Note.title.like(like), Note.content.like(like), Tag.name.like(like)))
        .order_by(Note.updated_at.desc())
        .distinct()
        .all()
    )
    note_results = []
    for note in notes:
        content = note.content or ""
        pos = content.lower().find(keyword.lower())
        start = max(pos - 60, 0) if pos >= 0 else 0
        snippet = content[start : start + 180]
        note_results.append(
            {
                "type": "note",
                "id": note.id,
                "title": note.title,
                "snippet": snippet,
                "tags": [{"id": tag.id, "name": tag.name, "color": tag.color} for tag in note.tags],
            }
        )
    files = (
        db.query(UploadedFile)
        .filter(
            or_(
                UploadedFile.original_name.like(like),
                UploadedFile.stored_name.like(like),
                UploadedFile.file_type.like(like),
                UploadedFile.parsed_text.like(like),
            )
        )
        .order_by(UploadedFile.created_at.desc())
        .all()
    )
    file_results = []
    for item in files:
        parsed_text = item.parsed_text or ""
        pos = parsed_text.lower().find(keyword.lower())
        start = max(pos - 60, 0) if pos >= 0 else 0
        snippet = parsed_text[start : start + 180] if parsed_text else item.file_type
        file_results.append(
            {
                "type": "file",
                "id": item.id,
                "title": item.original_name,
                "snippet": snippet,
                "file_type": item.file_type,
                "file_size": item.file_size,
                "created_at": item.created_at,
            }
        )
    return {"query": q, "notes": note_results, "files": file_results}
