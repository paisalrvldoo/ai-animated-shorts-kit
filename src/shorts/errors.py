"""Shared exception types."""
from __future__ import annotations


class ConfigError(Exception):
    """Invalid story/character/layout configuration. Carries every problem found."""

    def __init__(self, problems, source: str = ""):
        if isinstance(problems, str):
            problems = [problems]
        self.problems = list(problems)
        self.source = source
        head = f"{source}: " if source else ""
        super().__init__(head + "; ".join(self.problems))


class MediaError(Exception):
    """ffmpeg / ffprobe failure or unusable media."""
