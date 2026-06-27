from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.note import Note
from app.models.tag import Tag, note_tags
from app.schemas.note import NoteListItem
from app.schemas.tag import TagCreate, TagRead, TagUpdate

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("")
def list_tags(db: Session = Depends(get_db)) -> list[TagRead]:
    counts = dict(
        db.query(note_tags.c.tag_id, func.count(note_tags.c.note_id))
        .group_by(note_tags.c.tag_id)
        .all()
    )
    tags = db.query(Tag).order_by(Tag.name.asc()).all()
    return [
        TagRead(
            id=tag.id,
            name=tag.name,
            color=tag.color,
            created_at=tag.created_at,
            note_count=counts.get(tag.id, 0),
        )
        for tag in tags
    ]


@router.get("/{tag_id}/notes")
def list_tag_notes(
    tag_id: int,
    page: int = 1,
    pageSize: int = 10,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    tag = db.get(Tag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    safe_page = max(page, 1)
    safe_page_size = min(max(pageSize, 1), 100)
    query = (
        db.query(Note)
        .options(joinedload(Note.tags))
        .join(Note.tags)
        .filter(Tag.id == tag_id)
        .order_by(Note.updated_at.desc())
    )
    total = query.count()
    notes = query.offset((safe_page - 1) * safe_page_size).limit(safe_page_size).all()
    return {
        "items": [NoteListItem.model_validate(note) for note in notes],
        "total": total,
        "page": safe_page,
        "pageSize": safe_page_size,
        "totalPages": (total + safe_page_size - 1) // safe_page_size,
    }


@router.post("", response_model=TagRead, status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)) -> TagRead:
    tag = Tag(name=payload.name.strip(), color=payload.color)
    db.add(tag)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tag name already exists") from exc
    db.refresh(tag)
    return TagRead(
        id=tag.id,
        name=tag.name,
        color=tag.color,
        created_at=tag.created_at,
        note_count=0,
    )


@router.put("/{tag_id}", response_model=TagRead)
def update_tag(tag_id: int, payload: TagUpdate, db: Session = Depends(get_db)) -> TagRead:
    tag = db.get(Tag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    if payload.name is not None:
        tag.name = payload.name.strip()
    if payload.color is not None:
        tag.color = payload.color
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Tag name already exists") from exc
    db.refresh(tag)
    note_count = (
        db.query(func.count(note_tags.c.note_id))
        .filter(note_tags.c.tag_id == tag.id)
        .scalar()
        or 0
    )
    return TagRead(
        id=tag.id,
        name=tag.name,
        color=tag.color,
        created_at=tag.created_at,
        note_count=note_count,
    )


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: int, db: Session = Depends(get_db)) -> None:
    tag = db.get(Tag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
