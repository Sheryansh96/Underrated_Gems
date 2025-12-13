# src/db_helpers.py

from typing import Dict, Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from db_models import SessionLocal, Track
from db_models import UserTrackInteraction


def upsert_track_from_row(session: Session, row: Dict[str, Any]) -> Track:
    """
    Given a dict/Series with columns:
    track_id, name, artists, spotify_url, and feature columns,
    upsert into tracks table.
    """
    spotify_track_id = row["track_id"]

    track = session.query(Track).filter_by(spotify_track_id=spotify_track_id).one_or_none()
    if track is None:
        track = Track(
            spotify_track_id=spotify_track_id,
            name=row["name"],
            artists=row["artists"],
            spotify_url=row["spotify_url"],
        )

    # Update features if present
    for col in [
        "acousticness",
        "danceability",
        "energy",
        "instrumentalness",
        "key",
        "liveness",
        "loudness",
        "mode",
        "speechiness",
        "tempo",
        "valence",
    ]:
        if col in row and row[col] is not None:
            setattr(track, col, float(row[col]))

    session.add(track)
    return track


def save_tracks_from_df(df) -> None:
    """
    Save all tracks in a DataFrame (with feature columns) into DB.
    """
    session = SessionLocal()
    try:
        for _, r in df.iterrows():
            upsert_track_from_row(session, r.to_dict())
        session.commit()
    except IntegrityError:
        session.rollback()
        raise
    finally:
        session.close()

def log_interaction(spotify_track_id: str, action: str, source: str = "our_recommendation", user_id: int = 1):
    session = SessionLocal()
    try:
        track = session.query(Track).filter_by(spotify_track_id=spotify_track_id).one_or_none()
        if track is None:
            # we haven't saved this track yet; in a real system you'd upsert here
            session.close()
            return

        interaction = UserTrackInteraction(
            user_id=user_id,
            track_id=track.id,
            source=source,
            action=action,
        )
        session.add(interaction)
        session.commit()
    except IntegrityError:
        session.rollback()
        # ignore duplicate interaction
    finally:
        session.close()

def log_like_for_spotify_id(spotify_track_id: str, source: str = "spotify_like", user_id: int = 1):
    """
    Ensure there's a Track row for this spotify_track_id, then insert a 'like' interaction.
    """
    session: Session = SessionLocal()
    try:
        track = session.query(Track).filter_by(spotify_track_id=spotify_track_id).one_or_none()
        if track is None:
            # If track not found, we just skip for now
            # (You could choose to create a bare track row instead.)
            return

        interaction = UserTrackInteraction(
            user_id=user_id,
            track_id=track.id,
            source=source,
            action="like",
        )
        session.add(interaction)
        session.commit()
    except IntegrityError:
        # likely duplicate (because of the unique constraint) → ignore
        session.rollback()
    finally:
        session.close()