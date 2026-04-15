"""
Health check for Hermes providers/models.
"""

import httpx
import asyncio
from typing import Optional

def _is_anthropic_compatible(base_url: str) -> bool:
    """Check if base_url uses Anthropic API protocol."""
    return base_url.rstrip('/').endswith('/anthropic')




async def test_connection(base_url: str, api_key: str, model: str = "") -> dict:
    """Test a single API connection."""
    if not base_url:
        return {"success": False, "error": "No base_url provided"}
    if not api_key:
        return {"success": False, "error": "No api_key provided"}

    is_anthropic = _is_anthropic_compatible(base_url)
    
    if is_anthropic:
        # Anthropic API format
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or "claude-sonnet-4-20250514",
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 10,
        }
        endpoint = base_url.rstrip('/') + "/v1/messages"
    else:
        # OpenAI API format
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model or "gpt-4o-mini",
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5,
        }
        endpoint = base_url.rstrip('/') + "/chat/completions"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(endpoint, json=payload, headers=headers)
            if resp.status_code == 200:
                return {"success": True, "reachable": True, "authValid": True}
            elif resp.status_code == 401:
                return {
                    "success": True,
                    "reachable": True,
                    "authValid": False,
                    "error": "Invalid API key",
                }
            else:
                return {
                    "success": True,
                    "reachable": True,
                    "authValid": False,
                    "error": f"HTTP {resp.status_code}",
                }
    except httpx.TimeoutException:
        return {"success": False, "error": "Timeout"}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def test_provider_models(
    provider_id: str, base_url: str, api_key: str, models: list[str]
) -> list[dict]:
    """Test all models of a provider."""
    results = []
    for model_id in models:
        result = await test_connection(base_url, api_key, model_id)
        results.append(
            {
                "provider": provider_id,
                "model": model_id,
                **result,
            }
        )
    return results


async def test_all_models(providers: dict, env_vars: dict) -> list[dict]:
    """Test all models across all providers."""
    all_results = []
    for pid, p in providers.items():
        base_url = p.get("api") or p.get("base_url") or ""
        api_key_env = p.get("api_key_env", "")
        api_key = env_vars.get(api_key_env, "") if api_key_env else ""
        models = p.get("models", [])
        if models:
            results = await test_provider_models(pid, base_url, api_key, models)
            all_results.extend(results)
        elif base_url and api_key:
            result = await test_connection(base_url, api_key)
            all_results.append({"provider": pid, "model": "default", **result})
    return all_results


def get_env_vars() -> dict:
    """Read Hermes .env file."""
    env_path = HERMES_HOME / ".env"
    env_vars = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                env_vars[k.strip()] = v.strip()
    return env_vars


from pathlib import Path
import os

HERMES_HOME = Path(os.environ.get("HERMES_HOME", "/root/.hermes"))
