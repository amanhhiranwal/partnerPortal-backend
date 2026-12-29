from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import HeroSlide
from app.schemas.hero import HeroSlideOut

router = APIRouter(prefix="/hero-slides", tags=["hero"])


@router.get("", response_model=list[HeroSlideOut])
def list_hero_slides(db: Session = Depends(get_db)):
    return db.scalars(
        select(HeroSlide)
        .where(HeroSlide.is_active.is_(True))
        .order_by(HeroSlide.sort_order, HeroSlide.id)
    ).all()
