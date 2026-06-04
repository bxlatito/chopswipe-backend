from fastapi import FastAPI
from database import Base, engine
from models import User, Listing, Swipe, CartItem, Match, Notification
from fastapi.middleware.cors import CORSMiddleware
import auth
import listings
import swipes
import users

app = FastAPI(title="ChopSwipe API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create all database tables on startup
print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Done!")

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(listings.router)
app.include_router(swipes.router)
app.include_router(users.router)


# listings router will be added here once listings.py is built:
# from listings import router as listings_router
# app.include_router(listings_router)
