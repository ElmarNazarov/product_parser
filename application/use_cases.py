from __future__ import annotations

from domain.ports import ProductNormalizerPort


class NormalizeMessageUseCase:
    def __init__(self, normalizer: ProductNormalizerPort) -> None:
        self._normalizer = normalizer

    async def execute(self, text: str) -> dict:
        return await self._normalizer.normalize(text)
