# src/db_models.py

from datetime import datetime
from pathlib import Path
from typing import Optional
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    create_engine,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# Always point to the repo root DB file so we don't accidentally create
# multiple SQLite files when running scripts from different working dirs.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "music_rec.db"
DB_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DB_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()


class Track(Base):
    __tablename__ = "tracks"

    id = Column(Integer, primary_key=True)
    spotify_track_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    artists = Column(String, nullable=False)
    spotify_url = Column(String, nullable=False)

    # cached audio features
    acousticness = Column(Float)
    danceability = Column(Float)
    energy = Column(Float)
    instrumentalness = Column(Float)
    key = Column(Integer)
    liveness = Column(Float)
    loudness = Column(Float)
    mode = Column(Integer)
    speechiness = Column(Float)
    tempo = Column(Float)
    valence = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)


class UserTrackInteraction(Base):
    __tablename__ = "user_track_interactions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, default=1, index=True)  # single-user for now
    track_id = Column(Integer, ForeignKey("tracks.id"), nullable=False)

    # e.g. 'spotify_like', 'our_recommendation'
    source = Column(String, nullable=False)

    # e.g. 'like', 'dislike', 'skip', 'recommended'
    action = Column(String, nullable=False)

    timestamp = Column(DateTime, default=datetime.utcnow)

    track = relationship("Track")

    __table_args__ = (
        UniqueConstraint("user_id", "track_id", "source", "action", name="uix_user_track_source_action"),
    )


def init_db():
    Base.metadata.create_all(bind=engine)
