from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_role
from app.models import TrainingEntry, User, UserRole
from app.schemas.training import TrainingEntryCreate, TrainingEntryResponse
from app.services.privacy import assert_coach_can_view_training

router = APIRouter(prefix="/api/training", tags=["training"])


@router.post("/", response_model=TrainingEntryResponse, status_code=status.HTTP_201_CREATED)
def create_training_entry(
    payload: TrainingEntryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PLAYER)),
) -> TrainingEntry:
    entry = TrainingEntry(player_id=current_user.id, **payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/", response_model=list[TrainingEntryResponse])
def list_own_training(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PLAYER)),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
) -> list[TrainingEntry]:
    q = db.query(TrainingEntry).filter(TrainingEntry.player_id == current_user.id)
    if date_from is not None:
        q = q.filter(TrainingEntry.date >= date_from)
    if date_to is not None:
        q = q.filter(TrainingEntry.date <= date_to)
    return q.order_by(TrainingEntry.date.desc(), TrainingEntry.id.desc()).all()


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_own_training_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.PLAYER)),
) -> None:
    """Remove one of your own training entries.

    A session typed in twice, or logged on the wrong day, otherwise stays in
    the load calculation for the rest of the season: ACWR reads the last 28
    days, so a phantom session keeps pushing the risk score up long after
    anybody remembers entering it.

    Somebody else's entry answers 404 rather than 403. A player has no
    business learning which entry ids exist outside her own account.
    """
    entry = (
        db.query(TrainingEntry)
        .filter(TrainingEntry.id == entry_id, TrainingEntry.player_id == current_user.id)
        .one_or_none()
    )
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Training entry not found"
        )
    db.delete(entry)
    db.commit()


@router.get("/{player_id}", response_model=list[TrainingEntryResponse])
def list_player_training_for_coach(
    player_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.COACH)),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
) -> list[TrainingEntry]:
    assert_coach_can_view_training(db, current_user, player_id)
    q = db.query(TrainingEntry).filter(TrainingEntry.player_id == player_id)
    if date_from is not None:
        q = q.filter(TrainingEntry.date >= date_from)
    if date_to is not None:
        q = q.filter(TrainingEntry.date <= date_to)
    return q.order_by(TrainingEntry.date.desc(), TrainingEntry.id.desc()).all()
