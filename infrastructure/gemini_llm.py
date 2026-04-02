from __future__ import annotations

import asyncio
import json
import os

import google.generativeai as genai

from infrastructure.extraction_prompt import PRODUCT_EXTRACTION_SYSTEM


def _api_key() -> str:
    return (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("gemini_api_key", "").strip()
    )


class GeminiProductNormalizer:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        key = (api_key or _api_key()).strip()
        if not key:
            raise ValueError(
                "GEMINI_API_KEY is required for Gemini normalizer (optional alias: gemini_api_key)"
            )
        # 1.5-flash is widely available on the free tier; 2.0-flash often shows limit:0 until billing/other quota.
        self._model = model or os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
        genai.configure(api_key=key)
        self._generation_config = genai.GenerationConfig(
            temperature=0.1,
            response_mime_type="application/json",
        )
        self._model_client = genai.GenerativeModel(
            model_name=self._model,
            system_instruction=PRODUCT_EXTRACTION_SYSTEM,
            generation_config=self._generation_config,
        )

    async def normalize(self, text: str) -> dict:
        def _call() -> dict:
            response = self._model_client.generate_content(text)
            raw = (response.text or "").strip()
            if not raw:
                return {}
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return {"parse_error": "invalid_json", "snippet": raw[:2000]}

        return await asyncio.to_thread(_call)
