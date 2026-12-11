# CCTV Capture

Get the useful frames out of fixed-camera video. Draw a region, choose what counts as motion, and
keep one sharp picture of each thing that passes.

It is built on [kuration-sdk](https://github.com/kuration-ai/kuration-sdk), which it installs from
PyPI. The SDK chooses which frames or data windows to keep. CCTV Capture adds the video reading,
the motion and quality rules, and the browser app.

## Start

With Docker:

```bash
mkdir -p data
docker compose up -d --build
```

Or with Python 3.11 or newer:

```bash
pip install .
python -m cctv_capture.demo demo     # optional demo data
cctv-capture                         # cctv-capture --help lists the settings
```

Open <http://localhost:7333>. Put your files in `data/`, or upload them in the browser.

| To | Run |
|---|---|
| See the log | `docker compose logs -f` |
| Stop it | `docker compose down` |
| Update it after changing the code | `docker compose up -d --build` |

With Docker it starts again when Docker does, until you stop it. Your files stay in `data/`.

## Video frames

Upload an MP4, M4V or MOV, draw a region if you need one, set the rules, then click **Process
video**. Nothing is analysed until you do. By default the sharpest frame of each motion event is
kept: one image per vehicle passing a camera, for example.

**Draw a region** to count movement only where it matters. Choose Rectangle and drag, or choose
Polygon and click each corner, then the first one again. You can draw several. Drag a region or
its corners to adjust it, and press Delete to remove it. The browser remembers the regions for
each video.

| Rule | Default | What it means |
|---|---|---|
| Pixel change | 10 | How much a spot must brighten or darken between frames, out of 255 |
| Minimum area | 1% | How much of the region must be changing at once |
| Minimum duration | 0.2 s | Shorter movement is ignored |
| Minimum brightness | 10 | Average brightness of the whole picture, 0 to 255 |
| Minimum sharpness | 30 | Edge detail of the whole picture; blurry frames score low |
| One per event | on | Keep one frame each time something moves. An event ends after 1 s of stillness |
| One per interval | off | Keep one frame from each stretch of time instead, such as every second |
| Limit | 200 | The most frames to keep, and which to prefer when more pass |

**Show movement** highlights the parts of the current frame that count as moving, which helps
when choosing pixel change and area. The video is read once, so processing it again with
different rules or regions is quick.

**List or Grid**, above the extracted frames, shows them beside the video or as a grid in its
place. Click a frame in the grid to open it on the video.

Saved frames are downloaded as a ZIP and kept in `data/out/`:

```
frames/f000367_12.23s.jpg    full-resolution images: frame number and time
frames.csv                   each frame's scores, and when its event began and ended
settings.json                the rules and regions used
```

The motion rule suits a fixed camera. If the camera itself moves, the whole picture changes, so
keep one frame per interval instead. The rules measure movement and picture quality, not content:
they cannot tell a person from a vehicle, and headlights sweeping the road count as movement.

It reads recorded files. It does not connect to live cameras.

## Time series

Upload a CSV or Parquet file, or pick a folder of them to treat each file as a session, then click
**Process data**. It scores overlapping windows of rows, keeps the number you ask for, and saves
them as NumPy shards that `kuration.iter_shards(folder)` reads. Numeric columns must not have
blank cells.

## From Python

The same rules work without the browser:

```python
from cctv_capture import Rules, extract

lane = [(0.30, 0.0), (0.64, 0.0), (0.80, 1.0), (0.14, 1.0)]    # 0 to 1, from the top left
frames = extract("data/gate.mp4", "gate-frames", Rules(regions=[lane], min_area=2))
print(len(frames), "kept")
```

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `CCTV_CAPTURE_BIND` in `.env` | `127.0.0.1` | Where Docker accepts connections. `0.0.0.0` lets in your whole network |
| `CCTV_CAPTURE_MAX_UPLOAD_MB` in `compose.yaml` | `4096` | Largest upload. Files placed in `data/` have no limit |

There is no login: anyone who can reach the page can see and upload footage. Open it to a network
only if you trust everyone on it.

## Develop

```bash
pip install -e ".[dev]"
pytest
ruff check .
```
