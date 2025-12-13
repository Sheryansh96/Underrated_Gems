import numpy as np
import pandas as pd

from get_audio_features import fetch_liked_tracks_with_features, FEATURE_COLUMNS


def compute_taste_vector(limit: int = 50):
    """
    Fetch liked tracks with features and compute:
    - taste_vector: mean of feature columns
    - df: the underlying dataframe
    """
    df = fetch_liked_tracks_with_features(limit=limit)

    if df.empty:
        raise RuntimeError("No tracks with features available to compute taste vector.")

    # Keep only rows that have all required feature columns non-null
    feature_df = df.dropna(subset=FEATURE_COLUMNS)

    if feature_df.empty:
        raise RuntimeError("No rows have all required feature columns.")

    X = feature_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    taste_vec = X.mean(axis=0)  # average over tracks

    return taste_vec, feature_df


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two vectors.
    """
    num = np.dot(vec_a, vec_b)
    denom = np.linalg.norm(vec_a) * np.linalg.norm(vec_b)
    if denom == 0:
        return 0.0
    return float(num / denom)



def score_tracks_against_taste(df: pd.DataFrame, taste_vec: np.ndarray) -> pd.DataFrame:
    """
    Given a df with FEATURE_COLUMNS and a taste_vec,
    compute similarity for each track and return a dataframe with a new column 'similarity'.
    """
    sims = []

    for _, row in df.iterrows():
        track_vec = row[FEATURE_COLUMNS].to_numpy(dtype=float)
        sim = cosine_similarity(taste_vec, track_vec)
        sims.append(sim)

    df_with_scores = df.copy()
    df_with_scores["similarity"] = sims
    df_with_scores = df_with_scores.sort_values(by="similarity", ascending=False)

    return df_with_scores


if __name__ == "__main__":
    taste_vec, df = compute_taste_vector(limit=50)
    print("Taste vector:", taste_vec)

    scored = score_tracks_against_taste(df, taste_vec)

    # Show top 10 closest tracks to your taste vector (from your own liked tracks)
    print("\nTop 10 tracks closest to your taste profile:")
    print(scored[["name", "artists", "similarity"]].head(10))

