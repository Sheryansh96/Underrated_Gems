from get_audio_features import fetch_liked_tracks_with_features
from db_helper import save_tracks_from_df, log_like_for_spotify_id


def bootstrap_likes(limit: int = 50):
    """
    1. Fetch liked tracks with features from Spotify + Reccobeats
    2. Save/update them into tracks table
    3. Log 'like' interactions for each track
    """
    df = fetch_liked_tracks_with_features(limit=limit)
    if df.empty:
        print("No liked tracks found.")
        return

    # Step 2: ensure they're all in tracks table
    save_tracks_from_df(df)

    # Step 3: log likes
    for _, row in df.iterrows():
        spotify_id = row["track_id"]
        log_like_for_spotify_id(spotify_id, source="spotify_like")

    print(f"Bootstrapped {len(df)} likes from Spotify.")


if __name__ == "__main__":
    bootstrap_likes(limit=50)