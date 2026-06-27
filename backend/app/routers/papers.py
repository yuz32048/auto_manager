import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.file import UploadedFile
from app.models.paper import Paper, PaperAnalysisTask
from app.schemas.paper import PaperCompareRequest, PaperRead, PaperTaskRead
from app.services.paper_service import analyze_single_paper, compare_papers

router = APIRouter(prefix="/papers", tags=["papers"])


@router.get("", response_model=list[PaperRead])
def list_papers(db: Session = Depends(get_db)) -> list[Paper]:
    return db.query(Paper).order_by(Paper.updated_at.desc()).all()


@router.post("/analyze/{file_id}", response_model=PaperRead, status_code=status.HTTP_201_CREATED)
def analyze_paper(file_id: int, db: Session = Depends(get_db)) -> Paper:
    file = db.get(UploadedFile, file_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    if not file.parsed_text:
        raise HTTPException(status_code=400, detail="File has no parsed text")
    paper = db.query(Paper).filter(Paper.file_id == file_id).first()
    if not paper:
        paper = Paper(file_id=file_id, parsed_text=file.parsed_text, title=file.original_name)
        db.add(paper)
        db.flush()
    paper.parsed_text = file.parsed_text
    paper.title = paper.title or file.original_name
    paper.analysis_markdown = analyze_single_paper(file.parsed_text)
    db.commit()
    db.refresh(paper)
    return paper


@router.get("/{paper_id}", response_model=PaperRead)
def get_paper(paper_id: int, db: Session = Depends(get_db)) -> Paper:
    paper = db.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.post("/compare", response_model=PaperTaskRead, status_code=status.HTTP_201_CREATED)
def compare_paper_set(payload: PaperCompareRequest, db: Session = Depends(get_db)) -> PaperAnalysisTask:
    papers = db.query(Paper).filter(Paper.id.in_(payload.paper_ids)).all()
    if len(papers) != len(set(payload.paper_ids)):
        raise HTTPException(status_code=400, detail="Some paper ids do not exist")
    result = compare_papers([(paper.title or f"Paper {paper.id}", paper.parsed_text or "") for paper in papers])
    task = PaperAnalysisTask(
        title=payload.title,
        paper_ids=json.dumps(payload.paper_ids),
        result_markdown=result,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task
