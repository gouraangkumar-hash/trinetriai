"""High-performance async Gemini LLM service for Trinetri AI.

Provides direct HTTP/2 streaming integration with Google Generative AI (Gemini Flash)
using httpx, with zero bulky third-party dependencies, support for parallel calls,
Server-Sent Events (SSE) streaming, and graceful error handling.
"""

import asyncio
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Tuple
from zoneinfo import ZoneInfo

import httpx
from dotenv import load_dotenv

# Ensure local .env file is loaded if present (.env or Windows .env.txt)
for _fname in (".env", ".env.txt"):
    _ep = Path(__file__).resolve().parent.parent / _fname
    if _ep.exists():
        load_dotenv(dotenv_path=_ep)
        break

logger = logging.getLogger("trinetri.llm")

# httpx logs full request URLs at INFO; keep that quiet as defense-in-depth for secrets.
logging.getLogger("httpx").setLevel(logging.WARNING)

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
SYNTHESIS_MODEL = os.getenv("GEMINI_SYNTHESIS_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODEL = "gemini-helium"

PREFERRED_MODELS: List[str] = [
    "gemini-3.5-flash-lite",
    "gemini-helium",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
]

ROLE_MODEL_CHAINS: Dict[str, List[str]] = {
    "eyes": [
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-helium",
        "gemini-4-hydrogen",
    ],
    "synthesis": [
        "gemini-3.5-flash-lite",
        "gemini-helium",
        "gemini-4-hydrogen",
        "gemini-3.8-flash",
    ],
    "chat": [
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-helium",
        "gemini-4-hydrogen",
    ],
}

ROLE_THINKING_LEVELS: Dict[str, Dict[str, str]] = {
    "eyes": {
        "default": "LOW",
        "gemini-3.5-flash-lite": "MEDIUM",
    },
    "synthesis": {
        "default": "LOW",
        "gemini-3.5-flash-lite": "HIGH",
    },
    "chat": {
        "default": "LOW",
    },
}

PROBE_TIMEOUT_SECONDS = 20.0
RESERVE_TIMEOUT_SECONDS = 45.0
CHAT_TIMEOUT_SECONDS = 60.0
PROBE_COOLDOWN_SECONDS = 300.0
TRANSIENT_COOLDOWN_SECONDS = 60.0
NOT_FOUND_COOLDOWN_SECONDS = 3600.0
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

_FAST_PROBE_MODELS = {
    "gemini-helium",
    "gemini-4-helium",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
}

_EXCLUDED_MODEL_SUBSTRINGS = (
    "-tts",
    "-image",
    "nano-banana",
    "transcribe",
    "robotics",
    "computer-use",
    "customtools",
    "-omni-",
    "-live",
    "embedding",
)

_MINIMAL_THINKING_MODELS = {
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview",
    "gemini-helium",
    "gemini-4-helium",
}

_MODEL_CACHE: Dict[str, List[str]] = {}
_WORKING_MODEL_CACHE: Dict[str, str] = {}
_MODEL_COOLDOWNS: Dict[Tuple[str, str], float] = {}


def _model_cache_put(cache_key: str, models: List[str]) -> None:
    """Caches discovered models, capping cache at 64 entries using FIFO eviction."""
    if len(_MODEL_CACHE) >= 64 and cache_key not in _MODEL_CACHE:
        _MODEL_CACHE.pop(next(iter(_MODEL_CACHE)))
    _MODEL_CACHE[cache_key] = models


def _working_model_cache_put(cache_key: str, model: str) -> None:
    """Caches working default model, capping cache at 64 entries using FIFO eviction."""
    if len(_WORKING_MODEL_CACHE) >= 64 and cache_key not in _WORKING_MODEL_CACHE:
        _WORKING_MODEL_CACHE.pop(next(iter(_WORKING_MODEL_CACHE)))
    _WORKING_MODEL_CACHE[cache_key] = model


def _set_model_cooldown(cache_key: str, model: str, seconds: float) -> None:
    """Temporarily cools down a model for a given key fingerprint, FIFO-capped at 256 entries."""
    now = time.monotonic()
    key = (cache_key, model)
    # Prune expired entries first
    expired = [k for k, exp in _MODEL_COOLDOWNS.items() if exp <= now]
    for k in expired:
        _MODEL_COOLDOWNS.pop(k, None)
    if len(_MODEL_COOLDOWNS) >= 256 and key not in _MODEL_COOLDOWNS:
        _MODEL_COOLDOWNS.pop(next(iter(_MODEL_COOLDOWNS)))
    _MODEL_COOLDOWNS[key] = now + max(1.0, seconds)


def _is_model_cooled_down(cache_key: str, model: str) -> bool:
    """Returns True if the model is currently in cooldown, pruning expired entries."""
    key = (cache_key, model)
    exp = _MODEL_COOLDOWNS.get(key)
    if exp is None:
        return False
    if exp <= time.monotonic():
        _MODEL_COOLDOWNS.pop(key, None)
        return False
    return True


def is_supported_text_model(model_name: str) -> bool:
    """Returns True only for general-purpose Gemini text generation models."""
    name = (model_name or "").strip().lower()
    if not name.startswith("gemini-"):
        return False
    return not any(sub in name for sub in _EXCLUDED_MODEL_SUBSTRINGS)


def _get_role_models(role: Optional[str]) -> List[str]:
    """Returns the ordered preferred model chain for the specified role."""
    base = list(ROLE_MODEL_CHAINS[role]) if role in ROLE_MODEL_CHAINS else list(PREFERRED_MODELS)
    env_override = (
        os.getenv("GEMINI_SYNTHESIS_MODEL", "").strip()
        if role == "synthesis"
        else os.getenv("GEMINI_MODEL", "").strip()
    )
    if env_override:
        deduped = [env_override]
        for m in base:
            if m != env_override:
                deduped.append(m)
        return deduped
    return base


def _supports_thinking_level(model: str) -> bool:
    """Returns True for Gemini 3.x / 4.x / Helium models that accept thinkingConfig.thinkingLevel."""
    m = (model or "").strip().lower()
    return is_supported_text_model(m) and (
        m.startswith(("gemini-3.", "gemini-3-", "gemini-4-")) or m == "gemini-helium"
    )


def _resolve_thinking_level(
    model: str,
    role: Optional[str] = None,
    explicit_level: Optional[str] = None,
) -> Optional[str]:
    """Resolves the supported thinkingLevel preset for a model and role."""
    if not _supports_thinking_level(model):
        return None

    level = explicit_level
    if not level and role:
        role_map = ROLE_THINKING_LEVELS.get(role, {})
        level = role_map.get(model) or role_map.get("default")
    if not level:
        return None

    normalized = level.strip().upper()
    if normalized == "MINIMAL" and model.strip().lower() not in _MINIMAL_THINKING_MODELS:
        return "LOW"
    return normalized


def _is_daily_quota_error(resp_text: str) -> bool:
    """Detects daily (RPD) quota exhaustion so failover skips retry sleep immediately."""
    t = (resp_text or "").lower()
    return any(tok in t for tok in ("perday", "per_day", "requestsperday", "daily"))


def _get_model_policy(
    model: str,
    role: Optional[str],
    default_timeout: float,
    default_retries: int,
) -> Tuple[float, int, float]:
    """Returns (read_timeout, max_retries, transient_cooldown) for a model and role."""
    m = (model or "").strip().lower()
    if m in _FAST_PROBE_MODELS:
        if m == "gemini-3.8-flash" and role == "synthesis":
            return (RESERVE_TIMEOUT_SECONDS, 0, PROBE_COOLDOWN_SECONDS)
        return (PROBE_TIMEOUT_SECONDS, 0, PROBE_COOLDOWN_SECONDS)
    if role == "chat":
        return (min(default_timeout, CHAT_TIMEOUT_SECONDS), default_retries, TRANSIENT_COOLDOWN_SECONDS)
    return (default_timeout, default_retries, TRANSIENT_COOLDOWN_SECONDS)


def _seconds_until_midnight_pt() -> float:
    """Computes seconds remaining until midnight Pacific Time (when Gemini resets RPD)."""
    try:
        pt_tz = ZoneInfo("America/Los_Angeles")
        now_pt = datetime.now(pt_tz)
        next_midnight = (now_pt + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        secs = (next_midnight - now_pt).total_seconds()
        return max(60.0, min(86460.0, secs))
    except Exception:
        return 3600.0

# Astrology discusses death, health and conflict; relax only the default thresholds so
# legitimate readings are not blocked while still blocking clearly harmful output.
SAFETY_SETTINGS: List[Dict[str, str]] = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"},
]

# finishReason values that mean the model refused / was cut off by policy
_BLOCKED_FINISH_REASONS = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"}


def get_effective_api_key(client_key: Optional[str] = None) -> Optional[str]:
    """Resolves the active Gemini API key from client header or server environment."""
    if client_key and client_key.strip():
        return client_key.strip()
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not env_key:
        for fname in (".env", ".env.txt"):
            p = Path(__file__).resolve().parent.parent / fname
            if p.exists():
                load_dotenv(dotenv_path=p, override=True)
                break
        env_key = os.getenv("GEMINI_API_KEY", "").strip()
    return env_key if env_key else None


def _key_fingerprint(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()[:16]


def _auth_headers(api_key: str) -> Dict[str, str]:
    """Sends the key in a header so it never appears in URLs, logs, or tracebacks."""
    return {"x-goog-api-key": api_key, "Content-Type": "application/json"}


def _pick_fallback(
    available: List[str],
    exclude: Set[str],
    role: Optional[str] = None,
    cache_key: Optional[str] = None,
) -> Optional[str]:
    """Chooses an untried model respecting role priority and temporary cooldowns."""
    preferred = _get_role_models(role)

    def _not_cooled(m: str) -> bool:
        return not (cache_key and _is_model_cooled_down(cache_key, m))

    if available:
        for pref in preferred:
            if pref in available and pref not in exclude and _not_cooled(pref):
                return pref
        for cand in available:
            if cand not in exclude and _not_cooled(cand):
                return cand
        # If every untried candidate is currently cooled down, still try untried ones before hard-failing.
        for pref in preferred:
            if pref in available and pref not in exclude:
                return pref
        for cand in available:
            if cand not in exclude:
                return cand
        return None

    # Fallback directly to role preferred list when discovery returned empty or timed out
    for pref in preferred:
        if pref not in exclude and _not_cooled(pref):
            return pref
    for pref in preferred:
        if pref not in exclude:
            return pref
    return None


def _extract_error_message(resp_text: str, fallback: str) -> str:
    try:
        err_json = json.loads(resp_text)
        return err_json.get("error", {}).get("message", fallback)
    except Exception:
        return fallback


async def discover_available_models(api_key: Optional[str] = None) -> List[str]:
    """Queries Gemini ListModels endpoint to find supported general-purpose Gemini text models."""
    effective_key = get_effective_api_key(api_key)
    if not effective_key:
        return []

    cache_key = _key_fingerprint(effective_key)
    if cache_key in _MODEL_CACHE:
        return _MODEL_CACHE[cache_key]

    url = GEMINI_BASE_URL
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                url,
                headers=_auth_headers(effective_key),
                params={"pageSize": 100},
            )
            if resp.status_code == 200:
                data = resp.json()
                models = data.get("models", [])
                valid = []
                for m in models:
                    methods = m.get("supportedGenerationMethods", [])
                    if "generateContent" in methods:
                        raw_name = m.get("name", "")
                        clean_name = raw_name.replace("models/", "").strip()
                        if clean_name and is_supported_text_model(clean_name):
                            valid.append(clean_name)
                if valid:
                    _model_cache_put(cache_key, valid)
                    logger.info("Discovered %d active Gemini text models for key: %s", len(valid), valid[:5])
                    return valid
    except Exception as exc:
        logger.warning("Could not list models from Gemini API: %s", type(exc).__name__)

    return []


async def resolve_best_model(
    api_key: Optional[str] = None,
    requested_model: Optional[str] = None,
    role: Optional[str] = None,
) -> str:
    """Resolves the best active model for the given role, honoring per-model cooldowns."""
    if requested_model and requested_model.strip():
        return requested_model.strip()

    preferred = _get_role_models(role)
    effective_key = get_effective_api_key(api_key)
    if effective_key:
        cache_key = _key_fingerprint(effective_key)
        available = await discover_available_models(effective_key)

        for pref in preferred:
            if (not available or pref in available) and not _is_model_cooled_down(cache_key, pref):
                return pref
        if available:
            for cand in available:
                if not _is_model_cooled_down(cache_key, cand):
                    return cand
        for pref in preferred:
            if not available or pref in available:
                return pref
        if available:
            return available[0]

    return preferred[0] if preferred else DEFAULT_MODEL


class GeminiService:
    """Async client communicating directly with Google Generative Language API."""

    MAX_TRANSIENT_RETRIES = 1

    def __init__(self, timeout_seconds: float = 90.0):
        self.timeout_seconds = timeout_seconds
        self.timeout = httpx.Timeout(timeout_seconds, connect=15.0)

    @staticmethod
    def _build_payload(
        system_instruction: str,
        contents: List[Dict[str, Any]],
        temperature: float,
        max_output_tokens: int,
        thinking_level: Optional[str] = None,
    ) -> Dict[str, Any]:
        generation_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        }
        if thinking_level:
            generation_config["thinkingConfig"] = {"thinkingLevel": thinking_level}
        return {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": contents,
            "generationConfig": generation_config,
            "safetySettings": SAFETY_SETTINGS,
        }

    @staticmethod
    async def _next_model_on_fallback(
        effective_key: str,
        tried: Set[str],
        role: Optional[str] = None,
    ) -> Optional[str]:
        """Finds an untried fallback model respecting role priority and temporary cooldowns."""
        available = await discover_available_models(effective_key)
        return _pick_fallback(
            available,
            tried,
            role=role,
            cache_key=_key_fingerprint(effective_key),
        )

    _next_model_on_404 = _next_model_on_fallback

    async def generate_content(
        self,
        system_instruction: str,
        user_prompt: str,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.4,
        max_output_tokens: int = 3000,
        role: Optional[str] = None,
        thinking_level: Optional[str] = None,
        _retry_count: int = 0,
        _tried_models: Optional[Set[str]] = None,
    ) -> str:
        """Executes a single async generation call with role-based routing and auto-fallback."""
        effective_key = get_effective_api_key(api_key)
        if not effective_key:
            raise ValueError(
                "Gemini API Key is not configured. Please define GEMINI_API_KEY in your "
                "server environment or local .env file."
            )

        cache_key = _key_fingerprint(effective_key)
        active_model = model or await resolve_best_model(effective_key, role=role)
        tried = set(_tried_models or set())
        tried.add(active_model)

        effective_thinking = _resolve_thinking_level(
            active_model,
            role=role,
            explicit_level=thinking_level,
        )

        read_timeout, max_retries, transient_cooldown = _get_model_policy(
            active_model,
            role,
            self.timeout_seconds,
            self.MAX_TRANSIENT_RETRIES,
        )
        attempt_timeout = httpx.Timeout(read_timeout, connect=15.0)

        url = f"{GEMINI_BASE_URL}/{active_model}:generateContent"
        payload = self._build_payload(
            system_instruction,
            [{"role": "user", "parts": [{"text": user_prompt}]}],
            temperature,
            max_output_tokens,
            thinking_level=effective_thinking,
        )

        async with httpx.AsyncClient(timeout=attempt_timeout) as client:
            try:
                response = await client.post(url, json=payload, headers=_auth_headers(effective_key))

                if response.status_code == 404:
                    _set_model_cooldown(cache_key, active_model, NOT_FOUND_COOLDOWN_SECONDS)
                    fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                    if fallback:
                        logger.warning(
                            "Model %s returned 404, automatically switching to %s",
                            active_model,
                            fallback,
                        )
                        return await self.generate_content(
                            system_instruction,
                            user_prompt,
                            api_key=effective_key,
                            model=fallback,
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                            role=role,
                            thinking_level=thinking_level,
                            _retry_count=_retry_count,
                            _tried_models=tried,
                        )

                if response.status_code in (429, 503):
                    is_daily = response.status_code == 429 and _is_daily_quota_error(response.text)
                    if is_daily:
                        cooldown_secs = _seconds_until_midnight_pt()
                        _set_model_cooldown(cache_key, active_model, cooldown_secs)
                        fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                        if fallback:
                            logger.warning(
                                "Model %s hit daily RPD limit (429); cooling down %.0fs and failing over immediately to %s",
                                active_model,
                                cooldown_secs,
                                fallback,
                            )
                            return await self.generate_content(
                                system_instruction,
                                user_prompt,
                                api_key=effective_key,
                                model=fallback,
                                temperature=temperature,
                                max_output_tokens=max_output_tokens,
                                role=role,
                                thinking_level=thinking_level,
                                _retry_count=0,
                                _tried_models=tried,
                            )
                    elif _retry_count < max_retries:
                        backoff = 1.5 * (_retry_count + 1)
                        logger.warning(
                            "Gemini API returned status %d on %s, retrying in %.1fs (attempt %d/%d)...",
                            response.status_code,
                            active_model,
                            backoff,
                            _retry_count + 1,
                            max_retries,
                        )
                        await asyncio.sleep(backoff)
                        return await self.generate_content(
                            system_instruction,
                            user_prompt,
                            api_key=effective_key,
                            model=active_model,
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                            role=role,
                            thinking_level=thinking_level,
                            _retry_count=_retry_count + 1,
                            _tried_models=tried,
                        )
                    else:
                        # When transient retries are exhausted on current model, cool down briefly and failover
                        _set_model_cooldown(cache_key, active_model, transient_cooldown)
                        fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                        if fallback:
                            logger.warning(
                                "Model %s returned status %d after %d retries, cooling down %.0fs and failing over to %s",
                                active_model,
                                response.status_code,
                                max_retries,
                                transient_cooldown,
                                fallback,
                            )
                            return await self.generate_content(
                                system_instruction,
                                user_prompt,
                                api_key=effective_key,
                                model=fallback,
                                temperature=temperature,
                                max_output_tokens=max_output_tokens,
                                role=role,
                                thinking_level=thinking_level,
                                _retry_count=0,
                                _tried_models=tried,
                            )

                if response.status_code != 200:
                    err_detail = _extract_error_message(response.text, response.text)
                    raise RuntimeError(f"Gemini API Error ({response.status_code}): {err_detail}")

                data = response.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    prompt_feedback = data.get("promptFeedback") or {}
                    block_reason = prompt_feedback.get("blockReason")
                    if block_reason:
                        raise RuntimeError(f"Gemini generation blocked by safety policy ({block_reason})")
                    return ""

                content_obj = candidates[0].get("content") or {}
                parts = content_obj.get("parts") or []
                text = "".join(
                    part.get("text", "")
                    for part in parts
                    if isinstance(part, dict) and not part.get("thought")
                )

                finish_reason = candidates[0].get("finishReason")
                if finish_reason == "MAX_TOKENS":
                    logger.warning(
                        "Gemini response from %s was truncated (MAX_TOKENS, limit=%d)",
                        active_model,
                        max_output_tokens,
                    )
                elif finish_reason in _BLOCKED_FINISH_REASONS and not text.strip():
                    raise RuntimeError(f"Gemini generation blocked ({finish_reason})")
                return text

            except httpx.TimeoutException as exc:
                _set_model_cooldown(cache_key, active_model, transient_cooldown)
                fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                if fallback:
                    logger.warning(
                        "Model %s timed out (%s), cooling down %.0fs and failing over to %s",
                        active_model,
                        type(exc).__name__,
                        transient_cooldown,
                        fallback,
                    )
                    return await self.generate_content(
                        system_instruction,
                        user_prompt,
                        api_key=effective_key,
                        model=fallback,
                        temperature=temperature,
                        max_output_tokens=max_output_tokens,
                        role=role,
                        thinking_level=thinking_level,
                        _retry_count=0,
                        _tried_models=tried,
                    )
                raise RuntimeError(f"Network error communicating with Gemini API: {type(exc).__name__}")
            except httpx.RequestError as exc:
                raise RuntimeError(f"Network error communicating with Gemini API: {type(exc).__name__}")

    async def stream_generate_content(
        self,
        system_instruction: str,
        contents: List[Dict[str, Any]],
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.4,
        max_output_tokens: int = 4000,
        role: Optional[str] = None,
        thinking_level: Optional[str] = None,
        _retry_count: int = 0,
        _tried_models: Optional[Set[str]] = None,
    ) -> AsyncIterator[str]:
        """Streams tokens from Gemini API via Server-Sent Events (SSE) with role routing and auto-fallback."""
        effective_key = get_effective_api_key(api_key)
        if not effective_key:
            raise ValueError(
                "Gemini API Key is not configured. Please define GEMINI_API_KEY in your "
                "server environment or local .env file."
            )

        cache_key = _key_fingerprint(effective_key)
        active_model = model or await resolve_best_model(effective_key, role=role)
        tried = set(_tried_models or set())
        tried.add(active_model)

        effective_thinking = _resolve_thinking_level(
            active_model,
            role=role,
            explicit_level=thinking_level,
        )

        read_timeout, max_retries, transient_cooldown = _get_model_policy(
            active_model,
            role,
            self.timeout_seconds,
            self.MAX_TRANSIENT_RETRIES,
        )
        attempt_timeout = httpx.Timeout(read_timeout, connect=15.0)

        url = f"{GEMINI_BASE_URL}/{active_model}:streamGenerateContent?alt=sse"
        payload = self._build_payload(
            system_instruction,
            contents,
            temperature,
            max_output_tokens,
            thinking_level=effective_thinking,
        )

        emitted_any = False
        async with httpx.AsyncClient(timeout=attempt_timeout) as client:
            try:
                async with client.stream(
                    "POST", url, json=payload, headers=_auth_headers(effective_key)
                ) as response:
                    if response.status_code == 404:
                        _set_model_cooldown(cache_key, active_model, NOT_FOUND_COOLDOWN_SECONDS)
                        fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                        if fallback:
                            logger.warning(
                                "Stream model %s returned 404, falling back to %s",
                                active_model,
                                fallback,
                            )
                            async for tok in self.stream_generate_content(
                                system_instruction,
                                contents,
                                api_key=effective_key,
                                model=fallback,
                                temperature=temperature,
                                max_output_tokens=max_output_tokens,
                                role=role,
                                thinking_level=thinking_level,
                                _retry_count=_retry_count,
                                _tried_models=tried,
                            ):
                                yield tok
                            return

                    if response.status_code in (429, 503):
                        # Safe to retry: no tokens have been emitted before the status line.
                        err_bytes = await response.aread()
                        err_body = err_bytes.decode("utf-8", errors="replace")
                        is_daily = response.status_code == 429 and _is_daily_quota_error(err_body)
                        if is_daily:
                            cooldown_secs = _seconds_until_midnight_pt()
                            _set_model_cooldown(cache_key, active_model, cooldown_secs)
                            fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                            if fallback:
                                logger.warning(
                                    "Stream model %s hit daily RPD limit (429); cooling down %.0fs and failing over immediately to %s",
                                    active_model,
                                    cooldown_secs,
                                    fallback,
                                )
                                async for tok in self.stream_generate_content(
                                    system_instruction,
                                    contents,
                                    api_key=effective_key,
                                    model=fallback,
                                    temperature=temperature,
                                    max_output_tokens=max_output_tokens,
                                    role=role,
                                    thinking_level=thinking_level,
                                    _retry_count=0,
                                    _tried_models=tried,
                                ):
                                    yield tok
                                return
                        elif _retry_count < max_retries:
                            backoff = 1.5 * (_retry_count + 1)
                            logger.warning(
                                "Gemini stream returned status %d on %s, retrying in %.1fs (attempt %d/%d)...",
                                response.status_code,
                                active_model,
                                backoff,
                                _retry_count + 1,
                                max_retries,
                            )
                            await asyncio.sleep(backoff)
                            async for tok in self.stream_generate_content(
                                system_instruction,
                                contents,
                                api_key=effective_key,
                                model=active_model,
                                temperature=temperature,
                                max_output_tokens=max_output_tokens,
                                role=role,
                                thinking_level=thinking_level,
                                _retry_count=_retry_count + 1,
                                _tried_models=tried,
                            ):
                                yield tok
                            return
                        else:
                            _set_model_cooldown(cache_key, active_model, transient_cooldown)
                            fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                            if fallback:
                                logger.warning(
                                    "Stream model %s returned status %d after %d retries, cooling down %.0fs and failing over to %s",
                                    active_model,
                                    response.status_code,
                                    max_retries,
                                    transient_cooldown,
                                    fallback,
                                )
                                async for tok in self.stream_generate_content(
                                    system_instruction,
                                    contents,
                                    api_key=effective_key,
                                    model=fallback,
                                    temperature=temperature,
                                    max_output_tokens=max_output_tokens,
                                    role=role,
                                    thinking_level=thinking_level,
                                    _retry_count=0,
                                    _tried_models=tried,
                                ):
                                    yield tok
                                return
                        # If no fallback was available, surface the already-read error body cleanly
                        err_text = _extract_error_message(err_body, err_body)
                        raise RuntimeError(f"Gemini Streaming Error ({response.status_code}): {err_text}")

                    if response.status_code != 200:
                        err_bytes = await response.aread()
                        err_text = err_bytes.decode("utf-8", errors="replace")
                        err_text = _extract_error_message(err_text, err_text)
                        raise RuntimeError(f"Gemini Streaming Error ({response.status_code}): {err_text}")

                    finish_reason: Optional[str] = None
                    block_reason: Optional[str] = None

                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        feedback = chunk.get("promptFeedback") or {}
                        if feedback.get("blockReason"):
                            block_reason = feedback.get("blockReason")

                        candidates = chunk.get("candidates") or []
                        if candidates:
                            cand = candidates[0]
                            if cand.get("finishReason"):
                                finish_reason = cand.get("finishReason")
                            content_obj = cand.get("content") or {}
                            parts = content_obj.get("parts") or []
                            for part in parts:
                                if isinstance(part, dict) and not part.get("thought"):
                                    text_chunk = part.get("text", "")
                                    if text_chunk:
                                        emitted_any = True
                                        yield text_chunk

                    if finish_reason == "MAX_TOKENS":
                        logger.warning(
                            "Gemini stream from %s was truncated (MAX_TOKENS, limit=%d)",
                            active_model,
                            max_output_tokens,
                        )
                    if not emitted_any:
                        if block_reason:
                            raise RuntimeError(f"Gemini generation blocked by safety policy ({block_reason})")
                        if finish_reason in _BLOCKED_FINISH_REASONS:
                            raise RuntimeError(f"Gemini generation blocked ({finish_reason})")

            except httpx.TimeoutException as exc:
                if not emitted_any:
                    _set_model_cooldown(cache_key, active_model, transient_cooldown)
                    fallback = await self._next_model_on_fallback(effective_key, tried, role=role)
                    if fallback:
                        logger.warning(
                            "Stream model %s timed out (%s), cooling down %.0fs and failing over to %s",
                            active_model,
                            type(exc).__name__,
                            transient_cooldown,
                            fallback,
                        )
                        async for tok in self.stream_generate_content(
                            system_instruction,
                            contents,
                            api_key=effective_key,
                            model=fallback,
                            temperature=temperature,
                            max_output_tokens=max_output_tokens,
                            role=role,
                            thinking_level=thinking_level,
                            _retry_count=0,
                            _tried_models=tried,
                        ):
                            yield tok
                        return
                raise RuntimeError(f"Network error streaming from Gemini API: {type(exc).__name__}")
            except httpx.RequestError as exc:
                raise RuntimeError(f"Network error streaming from Gemini API: {type(exc).__name__}")


# Global singleton instance
gemini_service = GeminiService()
