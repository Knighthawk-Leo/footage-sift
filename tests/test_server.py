import io
import json
import socket
import threading
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

import pytest

from cctv_capture import server

ROAD = "demo/road camera.mp4"


@pytest.fixture
def ask(demo_folder, tmp_path, monkeypatch):
    """Send a request to a running server; returns (status, body)."""
    monkeypatch.setattr(server, "CONFIG", server.Config(data=tmp_path, demo=demo_folder))
    running = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=running.serve_forever, daemon=True).start()

    def send(path, body=None, method=None, content_type="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{running.server_port}{path}", body,
                                         {"Content-Type": content_type}, method=method)
        try:
            with urllib.request.urlopen(request) as reply:
                return reply.status, reply.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()
    yield send
    running.shutdown()
    running.server_close()


def events(reply) -> dict:
    """Merge the JSON lines of a reply."""
    merged = {}
    for line in reply[1].splitlines():
        merged.update(json.loads(line))
    return merged


@pytest.mark.parametrize("path", server.PAGES)
def test_page_files_are_served(ask, path):
    assert ask(path)[0] == 200


def test_process_save_and_download(ask):
    assert len(events(ask("/api/video/preview", {"source": ROAD}))["result"]["kept"]) == 7
    saved = events(ask("/api/video/export", {"source": ROAD}))["saved"]
    with zipfile.ZipFile(io.BytesIO(ask(f"/api/download?run={saved['run']}")[1])) as archive:
        assert sum(name.endswith(".jpg") for name in archive.namelist()) == 7
    run, = json.loads(ask("/api/runs")[1])["runs"]
    assert (run["run"], run["items"]) == (saved["run"], 7)


def test_looking_never_starts_a_scan(ask, monkeypatch):
    monkeypatch.setattr(server, "_SCANS", server.OrderedDict())
    looked = events(ask("/api/video/frame", {"source": ROAD, "frame": 0}))
    assert "Process this video" in looked["error"]
    assert "image" in events(ask("/api/video/poster", {"source": ROAD}))["result"]
    assert not server._SCANS and not server._JOBS


def test_uploads(ask, road, tmp_path):
    def upload(content, name="gate.mp4"):
        return json.loads(ask(f"/api/upload?name={name}", content, "PUT")[1])

    assert upload(road.read_bytes())["id"] == "data/uploads/gate.mp4"
    assert upload(road.read_bytes())["id"] == "data/uploads/gate.mp4"       # the same file again
    assert upload(b"another")["id"] == "data/uploads/gate (2).mp4"
    assert "error" in upload(b"x", "run.sh")
    assert upload(b"x", "..%2F..%2Foutside.mp4")["id"] == "data/uploads/outside.mp4"
    assert sorted(path.name for path in (tmp_path / "uploads").iterdir()) == [
        "gate (2).mp4", "gate.mp4", "outside.mp4"]


@pytest.mark.parametrize("source", [
    "data/../../etc/passwd.mp4", "demo/missing.mp4", "x/y.mp4", "", None])
def test_files_outside_the_folders_are_refused(ask, source):
    assert "error" in events(ask("/api/video/preview", {"source": source}))


@pytest.mark.parametrize("run", ["..", "../uploads", "%2Fetc", ""])
def test_downloads_outside_the_results_are_refused(ask, run):
    assert ask(f"/api/download?run={run}")[0] == 404


def test_other_websites_cannot_post(ask):
    assert ask("/api/video/preview", {"source": ROAD}, content_type="text/plain")[0] == 415


def test_a_busy_port_is_explained(tmp_path):
    with socket.create_server(("127.0.0.1", 0)) as busy:
        port = str(busy.getsockname()[1])
        with pytest.raises(SystemExit, match="Choose another port"):
            server.main(["--data", str(tmp_path), "--port", port])
