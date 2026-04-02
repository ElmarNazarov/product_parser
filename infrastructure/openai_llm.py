from __future__ import annotations

import asyncio
import json
import os

from openai import OpenAI

from infrastructure.extraction_prompt import PRODUCT_EXTRACTION_SYSTEM


class OpenAIProductNormalizer:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        key = api_key or os.environ.get("OPENAI_API_KEY", "").strip()
        if not key:
            raise ValueError("OPENAI_API_KEY is required for OpenAI normalizer")
        self._model = model or os.environ.get("OPENAI_MODEL", "gpt-5.4-mini")
        self._client = OpenAI(api_key=key)

    async def normalize(self, text: str) -> dict:
        def _call() -> dict:
            resp = self._client.chat.completions.create(
                model=self._model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": PRODUCT_EXTRACTION_SYSTEM},
                    {"role": "user", "content": text},
                ],
            )
            raw = resp.choices[0].message.content or "{}"
            return json.loads(raw)

        return await asyncio.to_thread(_call)
