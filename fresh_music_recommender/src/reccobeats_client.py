# src/reccobeats_client.py

from typing import List, Dict, Any
import requests


BASE_URL = "https://api.reccobeats.com/v1"


class ReccobeatsError(Exception):
    pass


def get_tracks_by_ids(spotify_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    Call ReccoBeats GET /v1/audio-features?ids=... to fetch audio features
    for multiple Spotify track IDs.

    Returns a dict:
        { spotify_id: { ...full track object from ReccoBeats... }, ... }
    """
    if not spotify_ids:
        return {}

    # ReccoBeats caps ids at 40 per request, so chunk if needed
    result: Dict[str, Dict[str, Any]] = {}
    headers = {"Accept": "application/json"}
    url = f"{BASE_URL}/audio-features"

    for i in range(0, len(spotify_ids), 40):
        chunk = spotify_ids[i : i + 40]
        ids_param = ",".join(chunk)

        resp = requests.get(url, headers=headers, params={"ids": ids_param}, timeout=10)
        # Debug chunk response
        print(f"Requesting audio features for chunk of {len(chunk)} tracks")

        if resp.status_code == 404:
            # No tracks found for this chunk, continue
            continue

        if resp.status_code != 200:
            raise ReccobeatsError(
                f"ReccoBeats error {resp.status_code}: {resp.text}"
            )

        data = resp.json()
        items = data.get("content", [])
        print(f"Received {len(items)} items in this chunk response")
        for item in items:
            if not isinstance(item, dict):
                continue

            href = item.get("href", "")
            sid = None
            if href and "track/" in href:
                sid = href.split("track/")[-1]

            if not sid:
                continue

            result[sid] = item

    return result
