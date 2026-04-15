"""
Hermes Web Admin - FastAPI backend.
"""

import os
import asyncio
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from fastapi import HTTPException
from pydantic import BaseModel
from typing import Optional

import hermes_config
import health_checker

app = FastAPI(title="Hermes Web Admin")

BASE_DIR = Path(__file__).parent.resolve()
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# --- Request Models ---
class ProviderIn(BaseModel):
    name: Optional[str] = None
    api: Optional[str] = None
    base_url: Optional[str] = None
    api_key_env: Optional[str] = None
    default_model: Optional[str] = None
    models: Optional[list] = None


class ModelIn(BaseModel):
    model_id: str
    name: Optional[str] = None


class ModelUpdateIn(BaseModel):
    name: Optional[str] = None


class TestConnectionIn(BaseModel):
    base_url: str
    api_key: str
    model: Optional[str] = None


class SetModelIn(BaseModel):
    default: str
    provider: str
    base_url: Optional[str] = None


# --- Config Routes ---
@app.get("/")
async def root():
    return RedirectResponse("/static/index.html")


@app.get("/api/config")
async def get_config():
    cfg = hermes_config.get_config()
    model = hermes_config.get_model()
    providers = hermes_config.get_providers()
    return {
        "success": True,
        "data": {
            "model": model,
            "providers": providers,
        },
    }


@app.get("/api/providers")
async def list_providers():
    providers = hermes_config.get_providers()
    return {"success": True, "providers": providers}


@app.post("/api/providers")
async def add_provider(provider_id: str, data: ProviderIn):
    data_dict = data.model_dump(exclude_none=True)
    result = hermes_config.add_provider(provider_id, data_dict)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed"))
    return result


@app.put("/api/providers/{provider_id}")
async def update_provider(provider_id: str, data: ProviderIn):
    data_dict = data.model_dump(exclude_none=True)
    result = hermes_config.update_provider(provider_id, data_dict)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed"))
    return result


@app.delete("/api/providers/{provider_id}")
async def delete_provider(provider_id: str):
    result = hermes_config.delete_provider(provider_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed"))
    return result


@app.post("/api/providers/{provider_id}/models")
async def add_model(provider_id: str, data: ModelIn):
    result = hermes_config.add_model(provider_id, data.model_id, data.model_dump())
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed"))
    return result


@app.delete("/api/providers/{provider_id}/models/{model_id}")
async def delete_model(provider_id: str, model_id: str):
    result = hermes_config.delete_model(provider_id, model_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Failed"))
    return result


@app.post("/api/model")
async def set_model(data: SetModelIn):
    result = hermes_config.set_model(data.default, data.provider, data.base_url or "")
    return result


# --- Action Routes ---
@app.post("/api/restart")
async def restart():
    return hermes_config.restart_gateway()


@app.post("/api/backup")
async def backup():
    return hermes_config.backup_config()


@app.post("/api/refresh-cache")
async def refresh_cache():
    r = hermes_config.restart_gateway()
    return {"success": True, "message": "Cache cleared and gateway restarted"}


@app.post("/api/test-connection")
async def test_connection(data: TestConnectionIn):
    result = await health_checker.test_connection(
        data.base_url, data.api_key, data.model or ""
    )
    return result


@app.get("/api/health")
async def health_all():
    cfg = hermes_config.get_config()
    providers = hermes_config.get_providers()
    env_vars = health_checker.get_env_vars()
    results = await health_checker.test_all_models(providers, env_vars)
    available = sum(1 for r in results if r.get("success") and r.get("reachable"))
    return {
        "success": True,
        "results": results,
        "summary": {
            "total": len(results),
            "available": available,
            "unavailable": len(results) - available,
        },
    }


@app.get("/api/health/{provider_id}")
async def health_one(provider_id: str, model_id: str = None):
    if model_id is None:
        raise HTTPException(status_code=400, detail="model_id query parameter is required")
    provider = hermes_config.get_provider(provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    env_vars = health_checker.get_env_vars()
    api_key_env = provider.get("api_key_env", "")
    api_key = env_vars.get(api_key_env, "") if api_key_env else ""
    base_url = provider.get("api") or provider.get("base_url", "")
    result = await health_checker.test_connection(base_url, api_key, model_id)
    return {
        "success": True,
        "results": [{"provider": provider_id, "model": model_id, **result}],
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=14580)
