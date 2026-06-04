from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from datetime import datetime

from database import get_db
from models import Swipe, CartItem, Match, Listing, User, AvailabilityStatus
from auth import require_student
from listings import ListingResponse

router = APIRouter(prefix="/swipes", tags=["Swipes"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class SwipeRequest(BaseModel):
    listing_id: int
    direction: str  # "right" or "left"


class SwipeResponse(BaseModel):
    message: str          # e.g. "Saved to cart!" or "Listing skipped"
    matched: bool         # True only on right swipe


class CartItemResponse(BaseModel):
    # What each item looks like inside the cart
    cart_item_id: int
    saved_at: datetime
    listing: ListingResponse

    class Config:
        from_attributes = True


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/", response_model=SwipeResponse, status_code=201)
def record_swipe(
    data: SwipeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student)  # students only
):
    """
    Core swipe endpoint.
    Right swipe  → saves Swipe + CartItem + Match
    Left swipe   → saves Swipe only
    """

    # ── Validation ─────────────────────────────────────────────────────────────

    # Rule 1 — does this listing even exist?
    listing = db.query(Listing).filter(Listing.id == data.listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Rule 2 — is it still available?
    if listing.availability != AvailabilityStatus.AVAILABLE:
        raise HTTPException(status_code=400, detail="This listing is no longer available")

    # Rule 3 — direction must be "right" or "left", nothing else
    if data.direction not in ("right", "left"):
        raise HTTPException(status_code=400, detail="Direction must be 'right' or 'left'")

    # Rule 4 — has this student already swiped this listing?
    already_swiped = db.query(Swipe).filter(
        Swipe.user_id == current_user.id,
        Swipe.listing_id == data.listing_id
    ).first()
    if already_swiped:
        raise HTTPException(status_code=400, detail="You have already swiped this listing")

    # ── Save the swipe ─────────────────────────────────────────────────────────
    # This always happens regardless of direction
    swipe = Swipe(
        user_id=current_user.id,
        listing_id=data.listing_id,
        direction=data.direction
    )
    db.add(swipe)

    # ── Right swipe — also save to cart and create a match ────────────────────
    if data.direction == "right":

        # CartItem — appears in the student's saved list
        cart_item = CartItem(
            user_id=current_user.id,
            listing_id=data.listing_id
        )
        db.add(cart_item)

        # Match — links student, vendor, and the listing together
        match = Match(
            buyer_id=current_user.id,
            vendor_id=listing.seller_id,  # pulled from the listing itself
            listing_id=data.listing_id
        )
        db.add(match)

        db.commit()
        return SwipeResponse(message="Saved to cart!", matched=True)

    # ── Left swipe — just record it and move on ────────────────────────────────
    db.commit()
    return SwipeResponse(message="Listing skipped", matched=False)


@router.get("/cart", response_model=List[CartItemResponse])
def get_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student)
):
    """
    Returns everything the student has swiped right on.
    Each item includes the full listing so the frontend can display it.
    Most recently saved items appear first.
    """
    # Fetch all cart items belonging to this student
    cart_items = db.query(CartItem).filter(
        CartItem.user_id == current_user.id
    ).order_by(CartItem.saved_at.desc()).all()

    # For each cart item, attach the listing object
    # We build the response manually so we can nest listing inside cart item
    result = []
    for item in cart_items:
        listing = db.query(Listing).filter(Listing.id == item.listing_id).first()
        if listing:  # skip if listing was deleted
            result.append(CartItemResponse(
                cart_item_id=item.id,
                saved_at=item.saved_at,
                listing=listing
            ))

    return result


@router.delete("/cart/{listing_id}", status_code=204)
def remove_from_cart(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_student)
):
    """
    Student removes a listing from their saved cart.
    Does NOT delete the swipe record — we still remember they swiped it
    so we don't show it again in the feed.
    """
    cart_item = db.query(CartItem).filter(
        CartItem.user_id == current_user.id,
        CartItem.listing_id == listing_id
    ).first()

    if not cart_item:
        raise HTTPException(status_code=404, detail="Item not found in your cart")

    db.delete(cart_item)
    db.commit()
    # 204 — nothing to return