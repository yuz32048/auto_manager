from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.note import Note
from app.models.tag import Tag

router = APIRouter(prefix="/favorites", tags=["favorites"])


@router.get("")
def list_favorites(q: str = "", type: str = "all", db: Session = Depends(get_db)) -> dict[str, object]:
    keyword = q.strip()
    like = f"%{keyword}%"
    items: list[dict[str, object]] = []

    if type in {"all", "note"}:
        query = db.query(Note).options(joinedload(Note.tags)).filter(Note.is_favorite.is_(True))
        if keyword:
            query = query.outerjoin(Note.tags).filter(or_(Note.title.like(like), Note.content.like(like), Tag.name.like(like))).distinct()
        for note in query.order_by(Note.updated_at.desc()).all():
            items.append(
                {
                    "type": "note",
                    "id": note.id,
                    "title": note.title,
                    "description": note.summary or note.content[:180],
                    "time": note.updated_at,
                    "tags": [{"id": tag.id, "name": tag.name, "color": tag.color} for tag in note.tags],
                }
            )

    if type in {"all", "file"}:
        query = db.query(UploadedFile).filter(UploadedFile.is_favorite.is_(True))
        if keyword:
            query = query.filter(
                or_(
                    UploadedFile.original_name.like(like),
                    UploadedFile.file_type.like(like),
                    UploadedFile.parsed_text.like(like),
                )
            )
        for item in query.order_by(UploadedFile.created_at.desc()).all():
            items.append(
                {
                    "type": "file",
                    "id": item.id,
                    "title": item.original_name,
                    "description": (item.parsed_text or item.file_type or "")[:180],
                    "time": item.created_at,
                    "file_type": item.file_type,
                    "file_size": item.file_size,
                }
            )

    items.sort(key=lambda item: str(item["time"]), reverse=True)
    return {"items": items, "total": len(items)}
