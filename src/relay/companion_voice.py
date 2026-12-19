"""Voice and language-model providers: interfaces only, no provider included.

The microphone is never opened by default. A push-to-talk session opens only after an explicit `start()`
while voice is enabled in the settings, closes on `stop()` or after `max_seconds`, and keeps no audio.
No real speech or language provider ships with Relay: `NullProvider` is the default and always refuses.
Real microphone capture is NOT implemented here; `capture` is injected by whoever integrates a recorder.
"""
from __future__ import annotations

import time
from typing import Callable, Protocol

from . import companion_core as core

CALLS = {"speech": 0, "language": 0}


class Unavailable(Exception):
    pass


class SpeechProvider(Protocol):
    name: str
    local: bool

    def transcribe(self, audio: bytes) -> str: ...


class LanguageProvider(Protocol):
    name: str
    local: bool

    def complete(self, prompt: str) -> str: ...


class NullProvider:
    name, local = "none", True

    def transcribe(self, audio: bytes) -> str:
        raise Unavailable("no speech provider is configured")

    def complete(self, prompt: str) -> str:
        raise Unavailable("no language model is configured: only typed rules work")


def transcribe(provider: SpeechProvider, audio: bytes) -> str:
    CALLS["speech"] += 1
    return provider.transcribe(audio)


def complete(provider: LanguageProvider, prompt: str) -> str:
    CALLS["language"] += 1
    return provider.complete(prompt)


class PushToTalk:
    """idle -> listening -> processing -> idle. The microphone is open only while `listening`."""

    def __init__(self, provider: SpeechProvider | None = None, capture: Callable[[], bytes] | None = None,
                 max_seconds: float = 30.0, clock: Callable[[], float] | None = None):
        self.provider = provider or NullProvider()
        self.capture = capture
        self.max_seconds = max_seconds
        self.clock = clock or time.monotonic
        self.state = "idle"
        self._started = 0.0

    @property
    def mic_open(self) -> bool:
        return self.state == "listening"

    def start(self) -> None:
        if not core.config()["voice"]:
            raise Unavailable("voice is off; turn it on yourself: relay companion config voice true")
        if isinstance(self.provider, NullProvider):
            raise Unavailable("no speech provider is configured")
        if self.capture is None:
            raise Unavailable("no microphone recorder is connected (not implemented in this build)")
        self.state, self._started = "listening", self.clock()
        core.audit("voice_start", {"provider": self.provider.name, "local": self.provider.local}, actor="user")

    def tick(self) -> None:
        """Called by the host regularly: closes the microphone if the limit passed."""
        if self.state == "listening" and self.clock() - self._started > self.max_seconds:
            self.state = "idle"
            core.audit("voice_timeout")

    def stop(self) -> str | None:
        """Release the key: close the microphone and transcribe what was captured, once."""
        if self.state != "listening":
            return None
        self.state = "processing"
        try:
            audio = self.capture() if self.capture else b""
            return transcribe(self.provider, audio)
        finally:
            self.state = "idle"  # audio is dropped here; nothing is written to disk
            core.audit("voice_stop")
