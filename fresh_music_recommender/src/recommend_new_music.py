# src/recommend_new_music.py

import numpy as np
import pandas as pd

from taste_vector import compute_taste_vector, cosine_similarity
from get_audio_features import FEATURE_COLUMNS
from reccobeats_recommendations import get_recommendations
from reccobeats_client import get_tracks_by_ids


def recommend_new_tracks(seed_limit=20, rec_limit=50, top_k=10):
    """
    1. Compute taste vector from your liked tracks
    2. Fetch recommended candidates from ReccoBeats
    3. Score them based on cosine similarity
    4. Return top_k recommendations
    """

    # Step 1: taste vector
    taste_vector, liked_df = compute_taste_vector(limit=seed_limit)

    seed_ids = liked_df["track_id"].tolist()

    # Step 2: get candidate tracks (ReccoBeats allows up to 5 seed IDs)
    candidates = get_recommendations(seed_ids, size=rec_limit)
    if not candidates:
        # No candidates returned; avoid downstream KeyErrors
        return pd.DataFrame(columns=["name", "artists", "spotify_url", "similarity"])

    rows = []
    seen_ids = set()
    for item in candidates:
        # Extract Spotify ID from href (primary) or id (fallback)
        href = item.get("href", "")
        sid = ""
        if isinstance(href, str) and "track/" in href:
            sid = href.split("track/")[-1]
        elif "id" in item:
            sid = item.get("id") or ""

        if not sid or sid in seen_ids:
            continue
        seen_ids.add(sid)

        # ✅ skip seeds – this is good
        if sid in seed_ids:
            continue

        row = {
            "track_id": sid,
            "name": item.get("trackTitle", item.get("name", "")),
            "artists": ", ".join(a["name"] for a in item.get("artists", [])),
            "spotify_url": item.get("href", ""),
        }

        rows.append(row)

    if not rows:
        return pd.DataFrame(columns=["name", "artists", "spotify_url", "similarity"])

    # Fetch audio features for candidate IDs (recommendations endpoint lacks them)
    candidate_ids = [r["track_id"] for r in rows]
    features_by_id = get_tracks_by_ids(candidate_ids)

    filtered_rows = []
    for row in rows:
        feat = features_by_id.get(row["track_id"], {})
        features = []
        skip = False
        for col in FEATURE_COLUMNS:
            val = feat.get(col)
            if val is None:
                skip = True
                break
            features.append(val)
        if skip:
            continue

        row_with_vec = dict(row)
        row_with_vec["vector"] = np.array(features, dtype=float)
        filtered_rows.append(row_with_vec)

    # Step 3: scoring
    scored = []
    for row in filtered_rows:
        sim = cosine_similarity(taste_vector, row["vector"])
        scored.append({
            "name": row["name"],
            "artists": row["artists"],
            "spotify_url": row["spotify_url"],
            "similarity": sim
        })
    
    df = pd.DataFrame(scored)
    if df.empty:
        # No rows made it through filtering; return empty
        return df

    df = df.sort_values(by="similarity", ascending=False)

    return df.head(top_k)


if __name__ == "__main__":
    df = recommend_new_tracks(seed_limit=20, rec_limit=50, top_k=10)
    print(df)
