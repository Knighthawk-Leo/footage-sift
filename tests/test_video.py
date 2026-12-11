import csv
import json

import av
import numpy as np
import pytest
from PIL import Image

from cctv_capture import Rules, extract, video

NEAR = [(0, .67), (1, .67), (1, .88), (0, .88)]
FAR = [(0, .50), (1, .50), (1, .62), (0, .62)]


@pytest.fixture(scope="module")
def scanned(road):
    return video.scan(road)


@pytest.mark.parametrize("regions, kept", [([], 7), ([NEAR], 4), ([FAR], 3), ([NEAR, FAR], 7)])
def test_one_frame_per_vehicle_in_the_region(scanned, regions, kept):
    choice = video.choose(scanned, Rules(regions=regions))
    assert choice["outcomes"].count("kept") == len(choice["kept"]) == kept


def test_reasons_for_rejecting(scanned):
    outcomes = video.choose(scanned, Rules())["outcomes"]
    assert (outcomes.count("dark"), outcomes.count("blurry")) == (1, 1)


def test_intervals_without_the_motion_rule(scanned):
    rules = Rules(require_motion=False, keep_per="interval", interval=2, min_brightness=0,
                  min_sharpness=0)
    assert len(video.choose(scanned, rules)["kept"]) == 20


def test_the_limit_is_kept(scanned):
    choice = video.choose(scanned, Rules(max_frames=3))
    assert len(choice["kept"]) == 3 and choice["outcomes"].count("spare") == 4


@pytest.mark.parametrize("wrong", [
    {"min_area": 0}, {"min_area": None}, {"min_duration": float("nan")}, {"prefer": "luck"},
    {"require_motion": False}, {"regions": [[(0, 0), (1, 1)]]},
    {"regions": [[(0, 0), (1, 0), (2, 1)]]}, {"regions": [NEAR] * 11}])
def test_wrong_rules_are_refused(wrong):
    with pytest.raises(ValueError):
        Rules(**wrong)


def test_frames_with_repeated_times_are_the_right_frames(repeated_times):
    with av.open(str(repeated_times)) as container:
        truth = [frame.to_image() for frame in container.decode(video=0)]
    scanned = video.scan(repeated_times)
    repeats = np.flatnonzero(np.diff(scanned.pts) == 0) + 1
    assert len(repeats) >= 5
    for index in repeats.tolist():
        (found, image), = video.read_frames(repeated_times, scanned, [index])
        assert found == index and image.tobytes() == truth[index].tobytes()


def test_a_playlist_named_mp4_is_refused(road, tmp_path):
    disguised = road.with_name("disguised.mp4")
    disguised.write_text(f"ffconcat version 1.0\nfile '{road.name}'\n")
    try:
        with pytest.raises(ValueError, match="could not be read"):
            video.scan(disguised)
    finally:
        disguised.unlink()


def test_extract_saves_frames_and_settings(road, tmp_path):
    kept = extract(road, tmp_path / "out", Rules(regions=[NEAR]))
    rows = list(csv.DictReader((tmp_path / "out/frames.csv").open()))
    assert len(kept) == len(rows) == 4
    for row in rows:
        with Image.open(tmp_path / "out" / row["file"]) as image:
            assert image.size == (960, 540)
    settings = json.loads((tmp_path / "out/settings.json").read_text())
    assert settings["frames_kept"] == 4 and len(settings["rules"]["regions"]) == 1
    with pytest.raises(ValueError, match="already holds"):
        extract(road, tmp_path / "out")
