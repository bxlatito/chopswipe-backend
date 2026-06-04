from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

#configuring the database into a file named chopswipe.db in the current directory
db_url = 'sqlite:///./chopswipe.db'

#connects code to data base
engine = create_engine(db_url)

#creates a session to interact with the database
SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

#coordinates database with objects 
Base = declarative_base()

#used to get a database session for each request and ensures it is closed after the request is done
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()