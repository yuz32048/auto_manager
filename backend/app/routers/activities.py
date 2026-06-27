from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.activity import Activity
from app.schemas.activity import ActivityRead

router = APIRouter(prefix="/activities", tags=["activities"])


@router.get("/recent", response_model=list[ActivityRead])
def recent_activities(limit: int = 20, db: Session = Depends(get_db)) -> list[Activity]:
    return db.query(Activity).order_by(Activity.created_at.desc()).limit(limit).all()
