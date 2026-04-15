# Hermes Web Admin Panel

Web-based management UI for Hermes Agent configuration.

## Features

- **Web UI**: Dark-themed admin panel for managing providers and models
- **Provider Management**: View and manage both user-defined and built-in providers
- **Model Health Check**: Test API connectivity for OpenAI and Anthropic-compatible endpoints
- **Scheduled Model Sync**: Automatically refresh free OpenRouter models daily via cron

## Quick Start

```bash
cd /opt/hermes-web-admin
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 14580
```

Access at `http://localhost:14580`

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/config` | Get full config |
| GET | `/api/providers` | List all providers |
| POST | `/api/test-connection` | Test API connection |
| GET | `/api/health` | Health check all models |

## Tech Stack

- **Backend**: FastAPI + uvicorn
- **Frontend**: Vanilla HTML/CSS/JS (SPA)
- **HTTP Client**: httpx (async)

## License

MIT
