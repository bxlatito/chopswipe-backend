from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine
from models import User, Listing, Swipe, CartItem, Match, Notification
import auth
import listings
import swipes
import users

app = FastAPI(title="ChopSwipe API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Done!")

# TEMPORARY — remove after use
@app.get("/reset-db")
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return {"message": "Database reset successfully"}

app.include_router(auth.router)
app.include_router(listings.router)
app.include_router(swipes.router)
app.include_router(users.router)