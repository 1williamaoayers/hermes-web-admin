#!/usr/bin/env python3
import json
import sys
import os
import yaml
import datetime

try:
    data = json.loads(sys.stdin.read())
except Exception as e:
    print(f"ERROR parsing JSON: {e}", file=sys.stderr)
    sys.exit(1)

free_models = []
for m in data.get("data", []):
    p = m.get("pricing", {})
    price = float(p.get("prompt", 0) or 0) + float(p.get("completion", 0) or 0)
    if price == 0:
        ts = m.get("created", 0)
        free_models.append({
            "id": m["id"],
            "context": m.get("context_length", 32768),
            "created_ts": ts,
        })

free_models.sort(key=lambda x: x["created_ts"] or 0, reverse=True)

config_path = os.path.expanduser("~/.hermes/config.yaml")
with open(config_path, "r") as f:
    config = yaml.safe_load(f)

models_list = [fm["id"] for fm in free_models]

provider_entry = {
    "name": "OpenRouter Free Models",
    "api": "https://openrouter.ai/api/v1",
    "api_key_env": "OPENROUTER_API_KEY",
    "default_model": "openrouter/elephant-alpha",
    "models": models_list,
}

if "providers" not in config:
    config["providers"] = {}

config["providers"]["free-openrouter"] = provider_entry

with open(config_path, "w") as f:
    yaml.dump(config, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

print(f"Updated {len(free_models)} free models in providers.free-openrouter")
for fm in free_models[:5]:
    ts = datetime.datetime.fromtimestamp(fm["created_ts"]).strftime("%Y-%m-%d") if fm["created_ts"] else "N/A"
    print(f"  {ts} | {fm['context']:>10} | {fm['id']}")
if len(free_models) > 5:
    print(f"  ... and {len(free_models) - 5} more")
