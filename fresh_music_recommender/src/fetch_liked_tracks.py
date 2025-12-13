from spotify_client import get_spotify_client

def fetch_liked_tracks(limit: int = 20):
    sp = get_spotify_client()

    # Spotify returns results in pages of 20 by default.
    results = sp.current_user_saved_tracks(limit=limit)

    items = results.get("items", [])
    print(f"Found {len(items)} liked tracks (showing up to {limit}):\n")

    for idx, item in enumerate(items, start=1):
        track = item["track"]
        name = track["name"]
        artists = ", ".join(a["name"] for a in track["artists"])
        url = track["external_urls"]["spotify"]
        print(f"{idx}. {name} — {artists}")
        print(f"   {url}\n")

if __name__ == "__main__":
    fetch_liked_tracks(limit=22)