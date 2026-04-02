from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException

from application.use_cases import NormalizeMessageUseCase
from infrastructure.gemini_llm import GeminiProductNormalizer
from infrastructure.openai_llm import OpenAIProductNormalizer

router = APIRouter()

TextBody = Annotated[str, Body(..., media_type="text/plain", min_length=1)]


def get_openai_use_case() -> NormalizeMessageUseCase:
    try:
        return NormalizeMessageUseCase(OpenAIProductNormalizer())
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


def get_gemini_use_case() -> NormalizeMessageUseCase:
    try:
        return NormalizeMessageUseCase(GeminiProductNormalizer())
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


@router.post("/openai")
async def openai_normalize(
    text: TextBody,
    use_case: NormalizeMessageUseCase = Depends(get_openai_use_case),
) -> dict:
    return await use_case.execute(text)


@router.post("/gemini")
async def gemini_normalize(
    text: TextBody,
    use_case: NormalizeMessageUseCase = Depends(get_gemini_use_case),
) -> dict:
    try:
        return await use_case.execute(text)
    except Exception as e:
        msg = str(e)
        if "429" in msg or "Resource exhausted" in msg or "quota" in msg.lower():
            detail: dict | str
            if "limit: 0" in msg or "free_tier" in msg.lower():
                detail = {
                    "error": "gemini_quota_or_model_not_on_free_tier",
                    "message": "Google returned 429: no usable free-tier quota for this model/project (often limit:0 for gemini-2.0-flash).",
                    "hint": "Set GEMINI_MODEL=gemini-1.5-flash in .env, or enable billing / check AI Studio quotas.",
                    "docs": "https://ai.google.dev/gemini-api/docs/rate-limits",
                    "provider_excerpt": msg[:1200],
                }
            else:
                detail = {
                    "error": "gemini_rate_limited",
                    "message": "Gemini rate limit or quota exceeded.",
                    "provider_excerpt": msg[:1200],
                }
            raise HTTPException(status_code=429, detail=detail) from e
        raise HTTPException(status_code=502, detail=msg) from e
