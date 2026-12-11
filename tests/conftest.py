from pathlib import Path

import av
import numpy as np
import pytest

from cctv_capture import demo


@pytest.fixture(scope="session")
def demo_folder(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("demo")
    demo.main(folder)
    return folder


@pytest.fixture(scope="session")
def road(demo_folder) -> Path:
    return demo_folder / "road camera.mp4"


@pytest.fixture(scope="session")
def repeated_times(tmp_path_factory) -> Path:
    """Sixty different frames where every tenth repeats the time of the frame before it."""
    folder = tmp_path_factory.mktemp("repeats")
    plain, repeated = folder / "plain.mp4", folder / "repeated.mp4"
    with av.open(str(plain), "w") as output:
        stream = output.add_stream("libx264", rate=30, options={"g": "15", "bf": "0"})
        stream.width, stream.height, stream.pix_fmt = 320, 180, "yuv420p"
        for i in range(60):
            picture = np.zeros((180, 320, 3), np.uint8)
            picture[:, :(i + 1) * 5] = 200
            output.mux(stream.encode(av.VideoFrame.from_ndarray(picture, format="rgb24")))
        output.mux(stream.encode())
    with av.open(str(plain)) as source, av.open(str(repeated), "w") as output:
        original = source.streams.video[0]
        copy = output.add_stream_from_template(original)
        step = round(1 / 30 / original.time_base)
        for number, packet in enumerate(source.demux(original)):
            if packet.dts is None:
                continue
            # Decode times must advance, and a frame cannot be shown before it is decoded.
            packet.dts, packet.pts = number * step, number * step + 1
            if number and number % 10 == 0:
                packet.dts = packet.pts = (number - 1) * step + 1
            packet.stream = copy
            output.mux(packet)
    return repeated
