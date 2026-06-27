from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.activity import Activity
from app.models.note import Note
from app.models.tag import Tag
from app.schemas.note import NoteCreate, NoteListItem, NoteRead, NoteUpdate
from app.services.content_analysis import analyze_note_content

router = APIRouter(prefix="/notes", tags=["notes"])


def _load_tags(db: Session, tag_ids: list[int]) -> list[Tag]:
    if not tag_ids:
        return []
    tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
    if len(tags) != len(set(tag_ids)):
        raise HTTPException(status_code=400, detail="Some tag ids do not exist")
    return tags


def _record_activity(db: Session, note_id: int, action: str) -> None:
    db.add(Activity(note_id=note_id, action=action))


@router.get("", response_model=list[NoteListItem])
def list_notes(
    tag_id: int | None = None,
    favorite: bool | None = None,
    db: Session = Depends(get_db),
) -> list[Note]:
    query = db.query(Note).options(joinedload(Note.tags))
    if tag_id is not None:
        query = query.join(Note.tags).filter(Tag.id == tag_id)
    if favorite is not None:
        query = query.filter(Note.is_favorite == favorite)
    return query.order_by(Note.updated_at.desc()).all()


@router.get("/search", response_model=list[NoteListItem])
def search_notes(q: str = "", db: Session = Depends(get_db)) -> list[Note]:
    keyword = q.strip()
    query = db.query(Note).options(joinedload(Note.tags))
    if keyword:
        like = f"%{keyword}%"
        query = (
            query.outerjoin(Note.tags)
            .filter(or_(Note.title.like(like), Note.content.like(like), Tag.name.like(like)))
            .distinct()
        )
    return query.order_by(Note.updated_at.desc()).all()


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(payload: NoteCreate, db: Session = Depends(get_db)) -> Note:
    note = Note(
        title=payload.title.strip(),
        content=payload.content,
        summary=payload.summary,
        is_favorite=payload.is_favorite,
    )
    note.tags = _load_tags(db, payload.tag_ids)
    db.add(note)
    db.flush()
    analyze_note_content(note)
    _record_activity(db, note.id, "create")
    db.commit()
    db.refresh(note)
    return note


@router.get("/{note_id}", response_model=NoteRead)
def get_note(note_id: int, db: Session = Depends(get_db)) -> Note:
    note = db.query(Note).options(joinedload(Note.tags)).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    note.last_viewed_at = datetime.utcnow()
    _record_activity(db, note.id, "view")
    db.commit()
    db.refresh(note)
    return note


@router.put("/{note_id}", response_model=NoteRead)
def update_note(note_id: int, payload: NoteUpdate, db: Session = Depends(get_db)) -> Note:
    note = db.query(Note).options(joinedload(Note.tags)).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    if payload.title is not None:
        note.title = payload.title.strip()
    if payload.content is not None:
        note.content = payload.content
    if payload.summary is not None:
        note.summary = payload.summary
    if payload.is_favorite is not None:
        note.is_favorite = payload.is_favorite
    if payload.tag_ids is not None:
        note.tags = _load_tags(db, payload.tag_ids)
    analyze_note_content(note)
    _record_activity(db, note.id, "update")
    db.commit()
    db.refresh(note)
    return note


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, db: Session = Depends(get_db)) -> None:
    note = db.get(Note, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(note)
    db.commit()


@router.post("/{note_id}/favorite", response_model=NoteRead)
def toggle_favorite(note_id: int, db: Session = Depends(get_db)) -> Note:
    note = db.query(Note).options(joinedload(Note.tags)).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    note.is_favorite = not note.is_favorite
    _record_activity(db, note.id, "favorite" if note.is_favorite else "unfavorite")
    db.commit()
    db.refresh(note)
    return note
