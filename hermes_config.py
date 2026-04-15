"""
Hermes config.yaml read/write operations.
"""

import os
import yaml
import shutil
import datetime
from pathlib import Path
from typing import Any, Optional

HERMES_HOME = Path(os.environ.get("HERMES_HOME", "/root/.hermes"))
CONFIG_PATH = HERMES_HOME / "config.yaml"
BACKUP_DIR = HERMES_HOME / "backups"


def _load_config() -> dict:
    """Load and parse config.yaml."""
    if not CONFIG_PATH.exists():
        return {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _save_config(cfg: dict) -> None:
    """Save config.yaml with backup."""
    BACKUP_DIR.mkdir(exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = BACKUP_DIR / f"config.yaml.bak.{ts}"
    shutil.copy2(CONFIG_PATH, backup_path)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.dump(cfg, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def _validate() -> bool:
    """Validate config.yaml can be parsed."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            yaml.safe_load(f)
        return True
    except Exception:
        return False


def get_config() -> dict:
    """Return full config."""
    return _load_config()


def get_model() -> dict:
    """Return model section: {default, provider, base_url}."""
    cfg = _load_config()
    model = cfg.get("model", {})
    return {
        "default": model.get("default", ""),
        "provider": model.get("provider", ""),
        "base_url": model.get("base_url", ""),
    }


def set_model(default: str, provider: str, base_url: str = "") -> dict:
    """Set default model and provider."""
    cfg = _load_config()
    if "model" not in cfg:
        cfg["model"] = {}
    cfg["model"]["default"] = default
    cfg["model"]["provider"] = provider
    if base_url:
        cfg["model"]["base_url"] = base_url
    elif "base_url" in cfg["model"]:
        del cfg["model"]["base_url"]
    _save_config(cfg)
    return {"success": True, "message": "Model updated"}


def get_providers_original() -> dict:
    """Return all providers as a dict keyed by id."""
    cfg = _load_config()
    return cfg.get("providers", {})


def get_provider(provider_id: str) -> Optional[dict]:
    """Return a single provider config."""
    providers = get_providers()
    return providers.get(provider_id)


def add_provider(provider_id: str, data: dict) -> dict:
    """Add a new provider."""
    cfg = _load_config()
    if "providers" not in cfg:
        cfg["providers"] = {}
    if provider_id in cfg["providers"]:
        return {"success": False, "error": f"Provider '{provider_id}' already exists"}
    cfg["providers"][provider_id] = {
        "name": data.get("name", provider_id),
        "api": data.get("api") or data.get("base_url", ""),
        "api_key_env": data.get("api_key_env", ""),
        "default_model": data.get("default_model", ""),
        "models": data.get("models", []),
    }
    _save_config(cfg)
    return {"success": True, "message": f"Provider '{provider_id}' added"}


def update_provider(provider_id: str, data: dict) -> dict:
    """Update an existing provider."""
    cfg = _load_config()
    providers = cfg.get("providers", {})
    if provider_id not in providers:
        return {"success": False, "error": f"Provider '{provider_id}' not found"}
    p = providers[provider_id]
    if "name" in data:
        p["name"] = data["name"]
    if "api" in data:
        p["api"] = data["api"]
    if "base_url" in data:
        p["api"] = data["base_url"]
    if "api_key_env" in data:
        p["api_key_env"] = data["api_key_env"]
    if "default_model" in data:
        p["default_model"] = data["default_model"]
    cfg["providers"] = providers
    _save_config(cfg)
    return {"success": True, "message": f"Provider '{provider_id}' updated"}


def delete_provider(provider_id: str) -> dict:
    """Delete a provider."""
    cfg = _load_config()
    providers = cfg.get("providers", {})
    if provider_id not in providers:
        return {"success": False, "error": f"Provider '{provider_id}' not found"}
    del providers[provider_id]
    cfg["providers"] = providers
    _save_config(cfg)
    return {"success": True, "message": f"Provider '{provider_id}' deleted"}


def add_model(provider_id: str, model_id: str, data: dict = None) -> dict:
    """Add a model to a provider."""
    cfg = _load_config()
    providers = cfg.get("providers", {})
    if provider_id not in providers:
        return {"success": False, "error": f"Provider '{provider_id}' not found"}
    p = providers[provider_id]
    models = p.get("models", [])
    if model_id in models:
        return {
            "success": False,
            "error": f"Model '{model_id}' already exists in provider",
        }
    models.append(model_id)
    p["models"] = models
    if data:
        if "default_model" not in p or not p["default_model"]:
            p["default_model"] = model_id
    cfg["providers"] = providers
    _save_config(cfg)
    return {"success": True, "message": f"Model '{model_id}' added to '{provider_id}'"}


def delete_model(provider_id: str, model_id: str) -> dict:
    """Delete a model from a provider."""
    cfg = _load_config()
    providers = cfg.get("providers", {})
    if provider_id not in providers:
        return {"success": False, "error": f"Provider '{provider_id}' not found"}
    p = providers[provider_id]
    models = p.get("models", [])
    if model_id not in models:
        return {"success": False, "error": f"Model '{model_id}' not found in provider"}
    models.remove(model_id)
    p["models"] = models
    cfg["providers"] = providers
    _save_config(cfg)
    return {
        "success": True,
        "message": f"Model '{model_id}' deleted from '{provider_id}'",
    }


def backup_config() -> dict:
    """Create a manual backup."""
    BACKUP_DIR.mkdir(exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = BACKUP_DIR / f"config.yaml.bak.{ts}"
    shutil.copy2(CONFIG_PATH, backup_path)
    return {"success": True, "backup": str(backup_path)}


def restart_gateway() -> dict:
    """Restart Hermes Gateway."""
    import subprocess

    try:
        subprocess.run(
            ["pkill", "-f", "hermes_cli.main gateway run"], capture_output=True
        )
        subprocess.Popen(
            [
                str(HERMES_HOME / "hermes-agent/venv/bin/python"),
                "-m",
                "hermes_cli.main",
                "gateway",
                "run",
                "--replace",
            ],
            cwd=str(HERMES_HOME),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return {"success": True, "message": "Gateway restarting"}
    except Exception as e:
        return {"success": False, "error": str(e)}


# Built-in provider registry (from Hermes curated model lists)
BUILTIN_PROVIDERS = {
    'anthropic': {
        'name': 'Anthropic',
        'api_key_env': 'ANTHROPIC_API_KEY',
        'base_url': 'https://api.anthropic.com/v1',
        'models': ['claude-opus-4-6', 'claude-sonnet-4-6', 'claude-opus-4-5-20251101', 'claude-sonnet-4-5-20250929', 'claude-opus-4-20250514', 'claude-sonnet-4-20250514', 'claude-haiku-4-5-20251001'],
    },
    'minimax': {
        'name': 'MiniMax',
        'api_key_env': 'MINIMAX_API_KEY',
        'base_url': 'https://api.minimaxi.com/v1',
        'models': ['MiniMax-M2.7', 'MiniMax-M2.5', 'MiniMax-M2.1', 'MiniMax-M2'],
    },
    'minimax-cn': {
        'name': 'MiniMax China',
        'api_key_env': 'MINIMAX_CN_API_KEY',
        'base_url': 'https://api.minimaxi.com/anthropic',
        'models': ['MiniMax-M2.7', 'MiniMax-M2.5', 'MiniMax-M2.1', 'MiniMax-M2'],
    },
    'openai': {
        'name': 'OpenAI',
        'api_key_env': 'OPENAI_API_KEY',
        'base_url': 'https://api.openai.com/v1',
        'models': ['gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'gpt-3.5-turbo'],
    },
    'gemini': {
        'name': 'Google Gemini',
        'api_key_env': 'GOOGLE_API_KEY',
        'base_url': 'https://generativelanguage.googleapis.com/v1beta',
        'models': ['gemini-3.1-pro-preview', 'gemini-3-flash-preview', 'gemini-3.1-flash-lite-preview', 'gemini-2.5-pro-experimental'],
    },
    'deepseek': {
        'name': 'DeepSeek',
        'api_key_env': 'DEEPSEEK_API_KEY',
        'base_url': 'https://api.deepseek.com/v1',
        'models': ['deepseek-chat', 'deepseek-reasoner'],
    },
}


def get_builtin_providers() -> dict:
    """Return built-in providers that have API keys configured."""
    import os
    result = {}
    for pid, pinfo in BUILTIN_PROVIDERS.items():
        env_var = pinfo.get('api_key_env', '')
        if env_var and os.environ.get(env_var):
            result[pid] = {
                'name': pinfo.get('name', pid),
                'api_key_env': env_var,
                'base_url': pinfo.get('base_url', ''),
                'source': 'built-in',
                'models': pinfo.get('models', []),
            }
    return result


def get_providers() -> dict:
    """Return all providers (user-defined + built-in with API keys)."""
    user_providers = get_providers_original()
    builtin_providers = get_builtin_providers()
    # Merge: user-defined providers take precedence
    result = {**builtin_providers, **user_providers}
    return result
