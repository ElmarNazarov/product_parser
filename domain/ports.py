from __future__ import annotations

from typing import Protocol


class ProductNormalizerPort(Protocol):
    async def normalize(self, text: str) -> dict:
        ...
