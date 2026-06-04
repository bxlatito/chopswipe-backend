from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime

from database import get_db
from models import Listing, User, AvailabilityStatus, FoodCategory
from auth import get_current_user, require_vendor

router = APIRouter(prefix="/listings", tags=["Listings"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class ListingCreate(BaseModel):
    title: str
    description: str
    price: float
    is_negotiable: bool = True
    category: FoodCategory
    hashtags: List[str] = []
    image_urls: List[str] = []


class ListingUpdate(BaseModel):
    # Everything is Optional — vendor may only want to change one field
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    is_negotiable: Optional[bool] = None
    category: Optional[FoodCategory] = None
    hashtags: Optional[List[str]] = None
    image_urls: Optional[List[str]] = None
    availability: Optional[AvailabilityStatus] = None


class ListingResponse(BaseModel):
    # Used for the swipe feed — no vendor contact info yet
    id: int
    title: str
    description: str
    price: float
    is_negotiable: bool
    category: FoodCategory
    hashtags: List[str]
    image_urls: List[str]
    availability: AvailabilityStatus
    seller_id: int
    created_at: datetime

    class Config:
        from_attributes = True  # lets Pydantic read SQLAlchemy objects directly


class VendorInfo(BaseModel):
    # Nested inside ListingDetailResponse
    full_name: str
    phone_number: Optional[str]
    location: Optional[str]

    class Config:
        from_attributes = True


class ListingDetailResponse(ListingResponse):
    # Extends ListingResponse and adds vendor contact info for "See More"
    vendor: VendorInfo


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/", response_model=ListingResponse, status_code=201)
def create_listing(
    data: ListingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_vendor)  # only vendors can create listings
):
    """
    Vendor creates a new food listing.
    require_vendor automatically rejects anyone who isn't a vendor.
    """
    new_listing = Listing(
        title=data.title,
        description=data.description,
        price=data.price,
        is_negotiable=data.is_negotiable,
        category=data.category,
        hashtags=data.hashtags,
        image_urls=data.image_urls,
        seller_id=current_user.id  # tie this listing to whoever is logged in
    )
    db.add(new_listing)
    db.commit()
    db.refresh(new_listing)
    return new_listing


@router.get("/", response_model=List[ListingResponse])
def get_feed(
    db: Session = Depends(get_db),
    category: Optional[FoodCategory] = None  # optional filter e.g. ?category=Drinks
):
    """
    Returns all available listings — this is the swipe feed.
    Students see these cards. Optional category filter included.
    """
    query = db.query(Listing).filter(Listing.availability == AvailabilityStatus.AVAILABLE)

    if category:
        query = query.filter(Listing.category == category)

    # Newest listings appear first
    listings = query.order_by(Listing.created_at.desc()).all()
    return listings


@router.get("/{listing_id}", response_model=ListingDetailResponse)
def get_listing_detail(
    listing_id: int,
    db: Session = Depends(get_db)
):
    """
    The 'See More' endpoint.
    Returns full listing details + vendor name, phone, and location.
    Any user (even unauthenticated) can view this.
    """
    listing = db.query(Listing).filter(Listing.id == listing_id).first()

    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Fetch the vendor who owns this listing
    vendor = db.query(User).filter(User.id == listing.seller_id).first()

    # Build the response manually — we're combining two objects (listing + vendor)
    return ListingDetailResponse(
        id=listing.id,
        title=listing.title,
        description=listing.description,
        price=listing.price,
        is_negotiable=listing.is_negotiable,
        category=listing.category,
        hashtags=listing.hashtags,
        image_urls=listing.image_urls,
        availability=listing.availability,
        seller_id=listing.seller_id,
        created_at=listing.created_at,
        vendor=VendorInfo(
            full_name=vendor.full_name,
            phone_number=vendor.phone_number,
            location=vendor.location
        )
    )


@router.put("/{listing_id}", response_model=ListingResponse)
def update_listing(
    listing_id: int,
    data: ListingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_vendor)
):
    """
    Vendor edits their own listing.
    Only the vendor who created it can edit it.
    """
    listing = db.query(Listing).filter(Listing.id == listing_id).first()

    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Ownership check — you can't edit someone else's listing
    if listing.seller_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only edit your own listings")

    # Only update fields the vendor actually sent — skip None values
    update_data = data.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(listing, field, value)

    db.commit()
    db.refresh(listing)
    return listing


@router.delete("/{listing_id}", status_code=204)
def delete_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_vendor)
):
    """
    Vendor deletes their own listing.
    Returns 204 No Content on success (standard for deletes).
    """
    listing = db.query(Listing).filter(Listing.id == listing_id).first()

    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Ownership check
    if listing.seller_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own listings")

    db.delete(listing)
    db.commit()
    # No return needed — 204 means "done, nothing to send back"