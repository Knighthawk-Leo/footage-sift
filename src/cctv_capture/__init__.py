"""CCTV Capture: keep the useful frames of fixed-camera video. Built on kuration-sdk."""
from importlib.metadata import version

from .video import Rules, extract

__version__ = version("cctv-capture")
__all__ = ["Rules", "__version__", "extract"]
