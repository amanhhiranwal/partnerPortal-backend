from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import BlogPost, NewsItem, Notification, Product, SpecSheet, User
from app.schemas.dashboard import BlogOut, DashboardOut, NewsOut, NotificationOut, ProductOut, SpecGroupOut, SpecSheetOut

router = APIRouter(tags=["dashboard"])
STORAGE = Path(__file__).resolve().parents[3] / "storage"


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notifications = db.scalars(
        select(Notification)
        .where((Notification.user_id == user.id) | (Notification.user_id.is_(None)))
        .order_by(Notification.id)
        .limit(3)
    ).all()
    news = db.scalars(select(NewsItem).order_by(NewsItem.sort_order)).all()
    arrivals = db.scalars(select(Product).where(Product.is_new.is_(True)).order_by(Product.id).limit(4)).all()
    blogs = db.scalars(select(BlogPost).order_by(BlogPost.published.desc()).limit(3)).all()
    sheets = db.scalars(select(SpecSheet).order_by(SpecSheet.sort_order)).all()

    groups: dict[str, list[SpecSheetOut]] = {}
    for s in sheets:
        groups.setdefault(s.company, []).append(SpecSheetOut.model_validate(s))

    return DashboardOut(
        notifications=[NotificationOut.model_validate(n) for n in notifications],
        news=[NewsOut.model_validate(n) for n in news],
        new_arrivals=[ProductOut.model_validate(p) for p in arrivals],
        blogs=[
            BlogOut(
                id=b.id,
                category=b.category,
                title=b.title,
                excerpt=b.excerpt,
                published=f"{b.published.day:02d} {b.published.strftime('%b %Y')}",
                read_minutes=b.read_minutes,
                image=b.image,
            )
            for b in blogs
        ],
        spec_sheets=[SpecGroupOut(company=c, items=items) for c, items in groups.items()],
    )


@router.get("/spec-sheets/{sheet_id}/download")
def download_spec_sheet(sheet_id: int, _: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sheet = db.get(SpecSheet, sheet_id)
    if sheet is None or not sheet.file_path:
        raise HTTPException(404, "Spec sheet not found")
    path = (STORAGE / sheet.file_path).resolve()
    if STORAGE.resolve() not in path.parents or not path.is_file():
        raise HTTPException(404, "File is not available")
    return FileResponse(path, media_type="application/pdf", filename=path.name)
