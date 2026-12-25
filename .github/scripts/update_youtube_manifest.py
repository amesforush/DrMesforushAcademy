#!/usr/bin/env python3
"""Build a public playlist manifest for the academy website."""
import json
import os
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3"
API_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
HANDLE = "@DrMesforushAcademy"

def get_json(endpoint, params):
    params["key"] = API_KEY
    url = f"{API}/{endpoint}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": "DrMesforushAcademy-YouTube-updater"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.load(response)

def main():
    if not API_KEY:
        print("YOUTUBE_API_KEY is not configured; skipping YouTube manifest update.")
        return

    channel = get_json("channels", {
        "part": "id,snippet,contentDetails",
        "forHandle": HANDLE,
        "maxResults": 1,
    })
    items = channel.get("items", [])
    if not items:
        raise RuntimeError(f"YouTube channel not found for handle {HANDLE}")
    channel_item = items[0]
    channel_id = channel_item["id"]

    playlists = []
    page_token = None
    while True:
        params = {
            "part": "id,snippet,contentDetails",
            "channelId": channel_id,
            "maxResults": 50,
        }
        if page_token:
            params["pageToken"] = page_token
        result = get_json("playlists", params)
        for item in result.get("items", []):
            snippet = item.get("snippet", {})
            thumbs = snippet.get("thumbnails", {})
            thumbnail = (
                thumbs.get("high") or thumbs.get("medium")
                or thumbs.get("default") or {}
            ).get("url", "")
            playlists.append({
                "id": item["id"],
                "title": snippet.get("title", "بدون عنوان"),
                "description": snippet.get("description", ""),
                "thumbnail": thumbnail,
                "publishedAt": snippet.get("publishedAt", ""),
                "itemCount": item.get("contentDetails", {}).get("itemCount", 0),
                "channelTitle": snippet.get("channelTitle", ""),
            })
        page_token = result.get("nextPageToken")
        if not page_token:
            break

    payload = {
        "channel": {
            "id": channel_id,
            "title": channel_item.get("snippet", {}).get("title", "Dr. Mesforoush Academy"),
            "handle": HANDLE,
            "url": "https://www.youtube.com/" + HANDLE,
        },
        "updatedAt": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "playlistCount": len(playlists),
        "playlists": playlists,
    }
    with open("videos.json", "w", encoding="utf-8", newline="\\n") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\\n")
    print(f"Updated videos.json with {len(playlists)} public playlists.")

if __name__ == "__main__":
    main()
