# src/reccobeats_recommendations.py

import requests
from typing import List, Dict, Any

BASE_URL = "https://api.reccobeats.com/v1"


class ReccobeatsError(Exception):
    pass


def get_recommendations(seed_ids: List[str], size: int = 50) -> List[Dict[str, Any]]:
    """
    Fetch candidate recommended tracks using ReccoBeats.
    seed_ids: list of Spotify track IDs (your liked songs)
    Returns a list of track objects with audio features included.
    ReccoBeats requires between 1 and 5 seeds, so we cap the list.
    """

    if not seed_ids:
        return []

    # Deduplicate while preserving order, then cap at 5 as required by the API
    unique_seed_ids = list(dict.fromkeys(seed_ids))
    seeds = unique_seed_ids[:5]

    if not seeds:
        return []

    # Reccobeats supports repeated query params for arrays, e.g.:
    # /v1/track/recommendation?seeds=ID1&seeds=ID2&size=10
    params = [("size", size)]
    for sid in seeds:
        params.append(("seeds", sid))

    url = f"{BASE_URL}/track/recommendation"
    headers = {"Accept": "application/json"}

    r = requests.get(url, headers=headers, params=params, timeout=10)
    if r.status_code != 200:
        raise ReccobeatsError(f"ReccoBeats error {r.status_code}: {r.text}")

    data = r.json()

    # Most endpoints in Reccobeats wrap results in "content"
    if isinstance(data, dict) and "content" in data:
        return data["content"]

    if isinstance(data, list):
        return data

    return [data]
