# src/get_audio_features.py

from typing import List

import pandas as pd

from spotify_client import get_spotify_client
from reccobeats_client import get_tracks_by_ids
from db_helper import save_tracks_from_df

FEATURE_COLUMNS: List[str] = [
    "danceability",
    "energy",
    "valence",
    "tempo",
    "acousticness",
    "instrumentalness",
    "liveness",
    "loudness",
    "speechiness",
    # adjust based on actual ReccoBeats response :contentReference[oaicite:2]{index=2}
]


def fetch_liked_tracks_with_features(limit: int = 20) -> pd.DataFrame:
    """
    Fetch your saved tracks from Spotify, then enrich each with
    audio features from ReccoBeats.
    """
    sp = get_spotify_client()

    results = sp.current_user_saved_tracks(limit=limit)
    items = results.get("items", [])
    print(len(items))
    if not items:
        print("No saved tracks found.")
        return pd.DataFrame()

    rows = []

    # 1) Collect Spotify IDs and metadata
    spotify_ids: List[str] = []
    meta_by_id = {}

    for item in items:
        track = item.get("track", {})
        track_id = track.get("id")
        name = track.get("name")
        artists = track.get("artists", [])

        if not track_id or not name or not artists:
            # Log tracks that have no Spotify ID (e.g., local/unavailable)
            print("Skipping track with no Spotify ID:", track.get("name"))
            continue

        artist_names = ", ".join(a["name"] for a in artists)
        popularity = track.get("popularity")
        spotify_url = track.get("external_urls", {}).get("spotify", "")

        spotify_ids.append(track_id)
        meta_by_id[track_id] = {
            "track_id": track_id,
            "name": name,
            "artists": artist_names,
            "popularity": popularity,
            "spotify_url": spotify_url,
        }

    if not spotify_ids:
        print("No tracks with valid Spotify IDs.")
        return pd.DataFrame()

    # 2) Fetch audio features from ReccoBeats in one call
    features_by_id = get_tracks_by_ids(spotify_ids)
    print(f"Requested features for {len(spotify_ids)} tracks; received {len(features_by_id)}.")
    missing_ids = set(spotify_ids) - set(features_by_id)
    if missing_ids:
        print("No features returned for IDs:", ", ".join(missing_ids))

    # 3) Merge metadata + features
    for sid in spotify_ids:
        meta = meta_by_id.get(sid)
        feat = features_by_id.get(sid)

        if meta is None or feat is None:
            # No features found for this track
            continue

        row = dict(meta)  # copy
        for col in FEATURE_COLUMNS:
            row[col] = feat.get(col)

        rows.append(row)

    df = pd.DataFrame(rows)

    if df.empty:
        print("No tracks ended up with audio features (check mapping).")
    else:
        print(f"Fetched {len(df)} tracks with audio features from Reccobeats.")
        save_tracks_from_df(df)  # 👈 cache tracks + features in DB


    return df


if __name__ == "__main__":
    df = fetch_liked_tracks_with_features(limit=50)
    print(df.head())
