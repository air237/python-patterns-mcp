"""Proxy — a stand-in for another object.

The proxy has the same interface as the real subject and controls access
to it (lazy loading, remote access, caching, access control). Client code
never sees the difference.

Three canonical flavours:

* **Virtual proxy** — defers creation of the expensive real subject until
  the first request (shown below with :class:`VideoLoader`).
* **Protection proxy** — checks permissions before delegating.
* **Remote proxy** — the real subject lives in another process/machine;
  the proxy hides the RPC.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Video(ABC):
    """The Subject interface — proxy and real subject share this shape."""

    @abstractmethod
    def play(self) -> str: ...


class ExpensiveVideo(Video):
    """The real subject — expensive to construct (imagine a large file
    being loaded from disk / decoded)."""

    def __init__(self, url: str) -> None:
        self.url = url
        # Pretend this is slow.
        self._payload = f"decoded({url})"

    def play(self) -> str:
        return f"Playing {self.url}: {self._payload}"


class VideoLoader(Video):
    """Virtual proxy — defers construction of :class:`ExpensiveVideo` until
    :meth:`play` is first called."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._real: ExpensiveVideo | None = None  # not loaded yet

    def play(self) -> str:
        if self._real is None:
            # First real request — construct the expensive object now.
            self._real = ExpensiveVideo(self._url)
        return self._real.play()
