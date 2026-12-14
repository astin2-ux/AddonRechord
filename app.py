import os
import re
import urllib.parse
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
IA_SEARCH = "https://archive.org/advancedsearch.php"
IA_METADATA = "https://archive.org/metadata/"
TIMEOUT = 15
USER_AGENT = "KPopFLAC-ReChordAddon/1.0 (personal-use addon)"

MANIFEST = {
    "id": "local.kpopflac.internetarchive",
    "name": "K-Pop FLAC · Internet Archive",
    "version": "1.0.0",
    "resources": ["search", "stream"],
    "allowDownloads": 0,
    "settings": [
        {
            "key": "quality",
            "type": "select",
            "default": "lossless",
            "options": [
                {"label": "FLAC only", "value": "lossless"}
            ]
        }
    ]
}

# Conservative allow-list: items without a recognized public-domain or
# Creative Commons license are not returned. Archive.org metadata is
# uploader-supplied; users should still verify an item's rights.
ALLOWED_LICENSE_MARKERS = (
    "creativecommons.org/publicdomain/",
    "creativecommons.org/licenses/by/",
    "creativecommons.org/licenses/by-sa/",
    "creativecommons.org/licenses/by-nc/",
    "creativecommons.org/licenses/by-nd/",
    "creativecommons.org/licenses/by-nc-sa/",
    "creativecommons.org/licenses/by-nc-nd/",
)

def ia_get(url, params=None):
    response = requests.get(
        url, params=params, timeout=TIMEOUT,
        headers={"User-Agent": USER_AGENT}
    )
    response.raise_for_status()
    return response.json()

def permitted_license(metadata):
    license_url = str(metadata.get("metadata", {}).get("licenseurl", "")).lower()
    return any(marker in license_url for marker in ALLOWED_LICENSE_MARKERS)

def flac_files(metadata):
    found = []
    for item in metadata.get("files", []):
        name = item.get("name", "")
        if name.lower().endswith(".flac") and item.get("source") != "metadata":
            found.append(item)
    return found

def track_from_item(identifier):
    meta = ia_get(IA_METADATA + urllib.parse.quote(identifier, safe=""))
    if not permitted_license(meta):
        return None
    candidates = flac_files(meta)
    if not candidates:
        return None
    # Prefer the largest FLAC file; avoids tiny embedded previews where possible.
    candidates.sort(key=lambda f: int(f.get("size", 0) or 0), reverse=True)
    md = meta.get("metadata", {})
    title = md.get("title") or identifier
    creator = md.get("creator") or md.get("artist") or "Unknown artist"
    if isinstance(creator, list):
        creator = ", ".join(str(x) for x in creator)
    if isinstance(title, list):
        title = str(title[0])
    album = md.get("album") or md.get("collection")
    duration = md.get("runtime") or md.get("length")
    try:
        duration = int(float(duration)) if duration else None
    except (ValueError, TypeError):
        duration = None
    return {
        "id": identifier,
        "title": str(title),
        "artist": str(creator),
        "album": str(album) if album else "",
        "duration": duration,
        "artworkURL": f"https://archive.org/services/img/{urllib.parse.quote(identifier, safe='')}",
        "format": "flac",
        "audioQuality": "LOSSLESS"
    }

@app.get("/")
def root():
    return jsonify({"name": MANIFEST["name"], "status": "ok",
                    "manifest": "/manifest.json", "health": "/health"})

@app.get("/manifest.json")
def manifest():
    return jsonify(MANIFEST)

@app.get("/health")
def health():
    return jsonify({"status": "ok", "catalogue": "Internet Archive",
                    "policy": "Only recognized public-domain/Creative Commons license metadata",
                    "flac_only": True})

@app.get("/search")
def search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"tracks": []})
    if len(q) > 180:
        return jsonify({"error": "Search query is too long", "tracks": []}), 400

    # Internet Archive's metadata is user-contributed. We require a FLAC
    # format match and independently inspect each item's file list/license.
    query = f'mediatype:audio AND format:FLAC AND ({q})'
    try:
        data = ia_get(IA_SEARCH, {
            "q": query,
            "fl[]": ["identifier", "title", "creator"],
            "rows": 30,
            "page": 1,
            "output": "json"
        })
        docs = data.get("response", {}).get("docs", [])
        tracks = []
        for doc in docs:
            identifier = doc.get("identifier")
            if not identifier:
                continue
            try:
                track = track_from_item(identifier)
                if track:
                    tracks.append(track)
            except requests.RequestException:
                continue
            except (ValueError, KeyError, TypeError):
                continue
            if len(tracks) >= 15:
                break
        return jsonify({"tracks": tracks, "total": len(tracks)})
    except requests.RequestException:
        return jsonify({"error": "Internet Archive is temporarily unavailable",
                        "tracks": []}), 502

@app.get("/stream/<path:track_id>")
def stream(track_id):
    try:
        meta = ia_get(IA_METADATA + urllib.parse.quote(track_id, safe=""))
        if not permitted_license(meta):
            return jsonify({"error": "No recognized public-domain/Creative Commons license metadata"}), 404
        candidates = flac_files(meta)
        if not candidates:
            return jsonify({"error": "No FLAC file is available for this item"}), 404
        candidates.sort(key=lambda f: int(f.get("size", 0) or 0), reverse=True)
        filename = candidates[0]["name"]
        media_url = (
            "https://archive.org/download/"
            + urllib.parse.quote(track_id, safe="")
            + "/"
            + urllib.parse.quote(filename, safe="")
        )
        return jsonify({
            "url": media_url,
            "format": "flac",
            "quality": "Lossless · FLAC (source-provided)",
            "codec": "flac",
            "container": "flac",
            "manifest": "none",
            "encrypted": False
        })
    except requests.RequestException:
        return jsonify({"error": "Internet Archive is temporarily unavailable"}), 502

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
