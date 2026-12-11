from typing import Protocol

from .models import Ball


class TargetSource(Protocol):
    def current_targets(self) -> list[Ball]:
        """Return the current snapshot in source order."""
        ...


def select_target(balls: list[Ball]) -> Ball | None:
    return balls[0] if balls else None
