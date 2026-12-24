"""Single interface for all LLM calls in repo-scout.

Every model call goes through call_llm() so changing models or providers later
only requires editing this file and config.py. Responses are cached to disk.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

import config

load_dotenv(config.BASE_DIR / ".env")


class LLMError(RuntimeError):
    """Raised when an LLM call fails after retries."""


def _cache_path(cache_dir: Path, payload: dict[str, Any]) -> Path:
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return cache_dir / f"{digest}.json"


def call_llm(
    prompt: str,
    *,
    model: str,
    system_instruction: str | None = None,
    response_schema: dict[str, Any] | None = None,
    use_cache: bool = True,
) -> str:
    """Call Gemini (with disk cache and 429 retry/backoff) and return text.

    Note: Does not pass custom temperature/top_p/top_k/penalties because
    gemini-3.5-flash-lite ignores or restricts them.
    """
    cache_dir = config.LLM_CACHE_DIR
    cache_dir.mkdir(parents=True, exist_ok=True)

    cache_key = {
        "provider": "gemini",
        "model": model,
        "system_instruction": system_instruction or "",
        "prompt": prompt,
        "response_schema": response_schema,
    }
    cache_file = _cache_path(cache_dir, cache_key)
    if use_cache and cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        return cached["text"]

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise LLMError("GEMINI_API_KEY is not set in .env or environment.")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=config.LLM_TIMEOUT_SECONDS * 1000),
    )

    gen_config_kwargs: dict[str, Any] = {}
    if system_instruction:
        gen_config_kwargs["system_instruction"] = system_instruction
    if response_schema is not None:
        gen_config_kwargs["response_mime_type"] = "application/json"
        gen_config_kwargs["response_schema"] = response_schema

    gen_config = types.GenerateContentConfig(**gen_config_kwargs) if gen_config_kwargs else None

    last_error: str | None = None
    for attempt in range(config.LLM_MAX_RETRIES):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=gen_config,
            )
            text = response.text or ""
            record = {
                "model": model,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "text": text,
            }
            if use_cache:
                cache_file.write_text(
                    json.dumps(record, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
            return text
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)
            err_lower = last_error.lower()
            is_retryable = any(
                marker in err_lower
                for marker in ("429", "resource_exhausted", "rate limit", "503", "unavailable", "timeout")
            )
            if is_retryable and attempt < config.LLM_MAX_RETRIES - 1:
                wait_seconds = min(5 * (2**attempt), 90)
                print(f"  [llm] Retryable error ({model}): waiting {wait_seconds}s...")
                time.sleep(wait_seconds)
                continue
            break

    raise LLMError(f"LLM call failed for model {model}: {last_error}")
