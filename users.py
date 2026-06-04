from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from database import get_db
from models import User
from auth import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class ProfileUpdate(BaseModel):
    # All fields optional — user may only want to update one thing
    full_name: Optional[str] = None
    phone_number: Optional[str] = None
    location: Optional[str] = None


class PublicProfileResponse(BaseModel):
    # What anyone can see about a user — NO password, NO email
    id: int
    full_name: str
    role: str
    phone_number: Optional[str]
    location: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PrivateProfileResponse(PublicProfileResponse):
    # Extends public profile — adds email, only shown to the user themselves
    email: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.put("/me", response_model=PrivateProfileResponse)
def update_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)  # any logged-in user
):
    """
    Lets any logged-in user update their own profile.
    Vendors should fill in phone_number and location so students
    can contact them from the 'See More' page.
    """

    # Only update fields that were actually sent — skip None values
    update_data = data.model_dump(exclude_none=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided to update")

    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me", response_model=PrivateProfileResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Returns the full profile of whoever is logged in.
    Includes email since it's your own account.
    """
    return current_user


@router.get("/{user_id}", response_model=PublicProfileResponse)
def get_public_profile(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Returns a user's public profile — visible to anyone.
    Used when a student wants to learn more about a vendor.
    Email is intentionally hidden here.
    """
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user