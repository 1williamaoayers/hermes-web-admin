#!/bin/bash
set -e

CONFIG_FILE="$HOME/.hermes/config.yaml"
ENV_FILE="$HOME/.hermes/.env"
LOG_FILE="$HOME/.hermes/logs/refresh-free-models.log"
BACKUP_FILE="$HOME/.hermes/config.yaml.bak.refresh-$(date +%Y%m%d-%H%M%S)"

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE" 2>/dev/null || true; }

source "$ENV_FILE"
API_KEY="$OPENROUTER_API_KEY"

if [ -z "$API_KEY" ]; then
    log "ERROR: OPENROUTER_API_KEY not found in $ENV_FILE"
    exit 1
fi

# Backup config before modifying
log "Backing up config to $BACKUP_FILE"
cp "$CONFIG_FILE" "$BACKUP_FILE"

log "Fetching free models and syncing config..."

# Fetch and update
curl -s "https://openrouter.ai/api/v1/models" \
    -H "Authorization: Bearer $API_KEY" \
    -H "HTTP-Referer: https://hermes-agent.nousresearch.com" \
    -H "X-Title: Hermes-Agent" \
    | python3 /root/.hermes/scripts/refresh-free-models-dynamic.py \
    >> "$LOG_FILE" 2>&1

if [ $? -ne 0 ]; then
    log "ERROR: Free model sync failed, restoring backup"
    cp "$BACKUP_FILE" "$CONFIG_FILE"
    exit 1
fi

# Verify update
NEW_COUNT=$(python3 -c "
import yaml
with open('$CONFIG_FILE') as f:
    cfg = yaml.safe_load(f)
count = len(cfg.get('providers', {}).get('free-openrouter', {}).get('models', []))
print(count)
")

log "Verified: providers.free-openrouter has $NEW_COUNT models"

if [ "$NEW_COUNT" -lt 1 ]; then
    log "ERROR: Verification failed (0 models), restoring backup"
    cp "$BACKUP_FILE" "$CONFIG_FILE"
    exit 1
fi

# Restart gateway to pick up new config
log "Restarting gateway..."
pkill -f "hermes_cli.main gateway run" || true
sleep 3
cd "$HOME/.hermes" && nohup /root/.hermes/hermes-agent/venv/bin/python -m hermes_cli.main gateway run --replace > /tmp/gateway_refresh.log 2>&1 &
sleep 5

# Verify gateway is running
if pgrep -f "hermes_cli.main gateway run" > /dev/null; then
    log "Gateway restarted successfully"
else
    log "ERROR: Gateway failed to restart"
    exit 1
fi
