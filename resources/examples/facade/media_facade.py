"""Facade — one small interface that hides a large complicated subsystem.

The subsystem stays exactly as it is; the facade adds no new capability,
it just gives client code a *small door* into a big house. When the
subsystem grows, only the facade changes.

Classic use case: audio/video subsystems, third-party SDKs, cross-service
orchestrators.
"""

from __future__ import annotations


# ── The (complicated) subsystem — many objects, many methods ─────────


class VideoDecoder:
    def decode(self, file: str) -> str:
        return f"decoded[{file}]"


class AudioMixer:
    def mix(self, stream: str) -> str:
        return f"mixed[{stream}]"


class BitrateEstimator:
    def estimate(self, decoded: str) -> int:
        return len(decoded) * 8


class Renderer:
    def render(self, decoded: str, bitrate: int) -> str:
        return f"rendered[{decoded} @ {bitrate}bps]"


# ── The facade — one method, minimal surface ─────────────────────────


class MediaFacade:
    """Encapsulates the video/audio subsystem behind a single ``play`` call.

    Client code never sees the decoder, mixer, estimator, or renderer.
    """

    def __init__(self) -> None:
        # Facade owns the subsystem objects.
        self._decoder = VideoDecoder()
        self._mixer = AudioMixer()
        self._estimator = BitrateEstimator()
        self._renderer = Renderer()

    def play(self, file: str) -> str:
        """The single entry point client code needs."""
        decoded = self._decoder.decode(file)
        mixed = self._mixer.mix(decoded)
        bitrate = self._estimator.estimate(mixed)
        return self._renderer.render(mixed, bitrate)
