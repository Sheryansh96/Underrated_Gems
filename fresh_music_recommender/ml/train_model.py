import os
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
import joblib

# Allow running as a script; add ../src to import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from db_models import DB_URL  # type: ignore  # resolved via runtime path tweak
from get_audio_features import FEATURE_COLUMNS  # type: ignore


def load_data_from_db() -> pd.DataFrame:
    """
    Build a training dataframe with:
    - feature columns from tracks
    - label: 1 for liked tracks, 0 for sampled non-liked tracks
    """
    engine = create_engine(DB_URL)

    liked_query = """
    SELECT
      t.spotify_track_id,
      t.name,
      t.artists,
      t.acousticness,
      t.danceability,
      t.energy,
      t.instrumentalness,
      t.key,
      t.liveness,
      t.loudness,
      t.mode,
      t.speechiness,
      t.tempo,
      t.valence
    FROM user_track_interactions uti
    JOIN tracks t ON uti.track_id = t.id
    WHERE uti.action = 'like';
    """

    liked_df = pd.read_sql(liked_query, engine)
    liked_df["label"] = 1

    if liked_df.empty:
        raise RuntimeError("No liked tracks found in interactions table.")

    negative_query = """
    SELECT
      t.spotify_track_id,
      t.name,
      t.artists,
      t.acousticness,
      t.danceability,
      t.energy,
      t.instrumentalness,
      t.key,
      t.liveness,
      t.loudness,
      t.mode,
      t.speechiness,
      t.tempo,
      t.valence
    FROM tracks t
    LEFT JOIN user_track_interactions uti
      ON uti.track_id = t.id AND uti.action = 'like'
    WHERE uti.id IS NULL;
    """
    neg_df = pd.read_sql(negative_query, engine)

    # Sample negatives to balance the dataset (same count as positives, or 2x)
    if not neg_df.empty:
        neg_sample = neg_df.sample(
            n=min(len(neg_df), len(liked_df) * 2),  # up to 2x positives
            random_state=42,
        )
        neg_sample["label"] = 0
    else:
        neg_sample = pd.DataFrame(columns=liked_df.columns)

    df = pd.concat([liked_df, neg_sample], ignore_index=True)

    # Drop rows with missing features
    df = df.dropna(subset=FEATURE_COLUMNS + ["label"])

    return df


def train_and_save_model(model_path: str = "models/recommender.pkl"):
    os.makedirs("models", exist_ok=True)

    df = load_data_from_db()
    print(f"Training on {len(df)} samples ({df['label'].sum()} positives).")

    print(df.head)

    X = df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y = df["label"].to_numpy(dtype=int)

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = GradientBoostingClassifier(random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict_proba(X_val)[:, 1]
    auc = roc_auc_score(y_val, y_pred)
    print("Validation AUC:", auc)

    joblib.dump(model, model_path)
    print("Saved model to", model_path)


if __name__ == "__main__":
    train_and_save_model()
