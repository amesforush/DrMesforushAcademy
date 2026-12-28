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

def get_playlist_videos(playlist_id):
    """Return every available video in a public playlist, in playlist order."""
    videos = []
    page_token = None
    while True:
        params = {
            "part": "snippet,contentDetails",
            "playlistId": playlist_id,
            "maxResults": 50,
        }
        if page_token:
            params["pageToken"] = page_token
        result = get_json("playlistItems", params)
        for entry in result.get("items", []):
            snippet = entry.get("snippet", {})
            video_id = snippet.get("resourceId", {}).get("videoId")
            if not video_id:
                continue
            thumbs = snippet.get("thumbnails", {})
            thumbnail = (
                thumbs.get("high") or thumbs.get("medium")
                or thumbs.get("default") or {}
            ).get("url", "")
            videos.append({
                "id": video_id,
                "title": snippet.get("title", "ویدیوی بدون عنوان"),
                "description": snippet.get("description", ""),
                "thumbnail": thumbnail,
                "publishedAt": snippet.get("publishedAt", ""),
                "position": snippet.get("position", len(videos)),
            })
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    return videos



def get_all_uploads(uploads_playlist_id):
    """Return every available channel upload, including videos outside public playlists."""
    videos = []
    page_token = None
    while True:
        params = {
            "part": "snippet,contentDetails",
            "playlistId": uploads_playlist_id,
            "maxResults": 50,
        }
        if page_token:
            params["pageToken"] = page_token
        result = get_json("playlistItems", params)
        for entry in result.get("items", []):
            snippet = entry.get("snippet", {})
            video_id = snippet.get("resourceId", {}).get("videoId")
            if not video_id:
                continue
            thumbs = snippet.get("thumbnails", {})
            thumbnail = (
                thumbs.get("high") or thumbs.get("medium")
                or thumbs.get("default") or {}
            ).get("url", "")
            details = entry.get("contentDetails", {})
            videos.append({
                "id": video_id,
                "title": snippet.get("title", "ویدیوی بدون عنوان"),
                "description": snippet.get("description", ""),
                "thumbnail": thumbnail,
                "publishedAt": details.get("videoPublishedAt") or snippet.get("publishedAt", ""),
            })
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    return videos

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
    uploads_playlist_id = channel_item.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads")
    if not uploads_playlist_id:
        raise RuntimeError("YouTube uploads playlist was not found for the channel")
    all_videos = get_all_uploads(uploads_playlist_id)
    latest_videos = all_videos[:10]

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
                "videos": get_playlist_videos(item["id"]),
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
        "latestVideos": latest_videos,
        "allVideos": all_videos,
        "playlists": playlists,
    }
    with open("videos.json", "w", encoding="utf-8", newline="\n") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")
    total_videos = sum(len(playlist.get("videos", [])) for playlist in playlists)
    print(f"Updated videos.json with {len(playlists)} public playlists, {total_videos} playlist videos, {len(all_videos)} total channel uploads, and {len(latest_videos)} latest channel uploads.")
    if latest_videos:
        print("Newest channel upload: " + latest_videos[0]["title"] + " (" + latest_videos[0]["publishedAt"] + ")")

if __name__ == "__main__":
    main()
