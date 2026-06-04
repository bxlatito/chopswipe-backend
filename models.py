from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, ForeignKey, DateTime, Enum, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import enum

# ── Enums ─────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    STUDENT = "student"
    VENDOR = "vendor"

class FoodCategory(str, enum.Enum):
    MAIN_MEAL = "Main Meal"
    SNACKS = "Snacks"
    DRINKS = "Drinks"
    INGREDIENTS = "Ingredients"
    HOMEMADE = "Homemade"
    CUSTOM_ORDERS = "Custom Orders"

class AvailabilityStatus(str, enum.Enum):
    AVAILABLE = "available"
    SOLD_OUT = "sold_out"

# ── Table 1: Users ─────────────────────────────────────────────────────────────
# Added phone_number and location so students can contact vendors
# after clicking "See More" on a listing.

class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name     = Column(String, nullable=False)
    role          = Column(Enum(UserRole), nullable=False)
    phone_number  = Column(String, nullable=True)   # vendor contact number
    location      = Column(String, nullable=True)   # e.g. "Block C Canteen, UNILAG"
    hashtag_scores = Column(JSON, default={})
    created_at    = Column(DateTime(timezone=True), server_default=func.now())

# ── Table 2: Listings ──────────────────────────────────────────────────────────

class Listing(Base):
    __tablename__ = "listings"

    id            = Column(Integer, primary_key=True, index=True)
    title         = Column(String(100), nullable=False)
    description   = Column(String(1000), nullable=False)
    price         = Column(Float, nullable=False)
    is_negotiable = Column(Boolean, default=True)
    category      = Column(Enum(FoodCategory), nullable=False)
    hashtags      = Column(JSON, default=[])
    image_urls    = Column(JSON, default=[])
    availability  = Column(Enum(AvailabilityStatus), default=AvailabilityStatus.AVAILABLE)
    seller_id     = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at    = Column(DateTime(timezone=True), server_default=func.now())
    updated_at    = Column(DateTime(timezone=True), onupdate=func.now())

# ── Table 3: Swipes ────────────────────────────────────────────────────────────

class Swipe(Base):
    __tablename__ = "swipes"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    direction  = Column(String, nullable=False)   # "right" or "left"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('user_id', 'listing_id', name='unique_user_listing_swipe'),
    )

# ── Table 4: Cart Items ────────────────────────────────────────────────────────
# Stores everything a student swiped right on.
# This is their "saved / interested" list — not a checkout basket.
# Students tap any item here to see full details + vendor contact info.

class CartItem(Base):
    __tablename__ = "cart_items"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    saved_at   = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('user_id', 'listing_id', name='unique_user_cart'),
    )

# ── Table 5: Matches ───────────────────────────────────────────────────────────
# Created when a student swipes right — links buyer, vendor, and listing.

class Match(Base):
    __tablename__ = "matches"

    id         = Column(Integer, primary_key=True, index=True)
    buyer_id   = Column(Integer, ForeignKey("users.id"), nullable=False)
    vendor_id  = Column(Integer, ForeignKey("users.id"), nullable=False)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    status     = Column(String, default="active")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# ── Table 6: Notifications ─────────────────────────────────────────────────────

class Notification(Base):
    __tablename__ = "notifications"

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    title      = Column(String, nullable=False)
    message    = Column(String, nullable=False)
    is_read    = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())