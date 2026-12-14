# K-Pop FLAC · Internet Archive (ReChord addon)

A small, self-hostable BitChord/ReChord HTTP addon. It searches Internet Archive
for audio items containing actual `.flac` files, and returns direct Archive.org
download URLs. It does **not** convert MP3/AAC into FLAC.

## Important catalogue limitation

Internet Archive is not a comprehensive K-pop store. Official TWICE, aespa and
BLACKPINK releases may not be available as legally shareable FLAC recordings.
This addon only returns items whose Archive.org metadata declares a recognized
Public Domain or Creative Commons license, and whose file list contains a
`.flac` file. Archive.org rights metadata is supplied by uploaders and is not
an independent legal verification; check the item page and license before use.
Do not upload or share copyrighted recordings without permission.

## Deploy free with Render

1. Download and unzip this project.
2. Create a GitHub repository and upload **all files inside** this folder.
3. Sign in to Render and choose **New → Web Service**.
4. Connect your GitHub repository.
5. Render should detect `render.yaml`. If it asks:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn --bind 0.0.0.0:$PORT app:app`
6. Deploy. Wait for the service to become Live.
7. Copy your Render URL, e.g. `https://your-service.onrender.com`.
8. Test these URLs in a browser:
   - `https://YOUR-SERVICE.onrender.com/health`
   - `https://YOUR-SERVICE.onrender.com/manifest.json`
   - `https://YOUR-SERVICE.onrender.com/search?q=classical`
9. In ReChord, open **Sources → Add an addon** and paste:
   `https://YOUR-SERVICE.onrender.com/manifest.json`

Free Render services may sleep when idle, so the first request can take a little
while. Render free-tier availability and limits can change.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:8080/manifest.json`.

A local URL only works on the same device/network and is not suitable for use
outside your home network without a secure public HTTPS tunnel/host.

## API

- `GET /manifest.json`
- `GET /health`
- `GET /search?q=artist%20or%20song`
- `GET /stream/ARCHIVE_ITEM_IDENTIFIER`

The stream response describes FLAC but intentionally omits sample rate and
bit depth because Archive.org metadata is not consistent enough to assert those
values reliably. The player can inspect the actual media stream.

## Troubleshooting

- **No results:** The Archive.org catalogue may not have matching licensed FLAC.
  Try a broader search such as `classical`, `jazz`, or an artist name.
- **502:** Internet Archive may be rate-limiting or temporarily unavailable.
- **Addon accepted but search empty:** This is a small Archive.org catalogue,
  not a general commercial K-pop streaming service.
- **ReChord says schema mismatch:** Send the exact error and your ReChord version;
  forks can differ from upstream BitChord's protocol.

## License

MIT for this addon code. This license does not grant rights to music indexed by
Internet Archive. Audio remains subject to its own rights and license.
