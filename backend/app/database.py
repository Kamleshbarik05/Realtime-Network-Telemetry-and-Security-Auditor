# backend/app/database.py

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "sqlite:///./network_analyzer.db"

# Create database engine.
# check_same_thread=False and busy timeout=10.0 prevent transient SQLite lock failures
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 10.0},
)

# Create a SessionLocal class. Each instance of SessionLocal will be a database session.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create a Base class. Later we will inherit from this class to create each database model.
Base = declarative_base()

# Dependency to get db session in FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
