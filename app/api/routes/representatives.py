from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Representative
from app.schemas.dashboard import RepresentativeOut

router = APIRouter(prefix="/representatives", tags=["representatives"])


@router.get("", response_model=list[RepresentativeOut])
def list_representatives(state: str | None = None, db: Session = Depends(get_db)):
    reps = db.scalars(select(Representative).order_by(Representative.name)).all()
    if state:
        # Show representatives covering the chosen state first-class; fall back to all when none match.
        matching = [r for r in reps if state in (r.states or [])]
        return matching or reps
    return reps
