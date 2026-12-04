<p align="center">
  <img src="docs/banner.jpg" alt="Ephemeral Messaging REST API" width="100%" />
</p>

# Ephemeral Messaging REST API

[![CI](https://github.com/deadheadtn/POC_storytel/actions/workflows/ci.yml/badge.svg)](https://github.com/deadheadtn/POC_storytel/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![Flask + Redis RQ](https://img.shields.io/badge/stack-Flask%20%2B%20Redis%20RQ-red.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A lightweight Flask + Redis/RQ REST API that lets authenticated users store ephemeral messages for **7 days** behind unguessable job IDs.

## Architecture

```mermaid
sequenceDiagram
    participant Client
    participant API as Flask API (app/main.py)
    participant DB as SQLite User Store
    participant Redis as Redis + RQ (7-Day TTL)

    Client->>API: POST /register (username, password)
    API->>DB: Store PBKDF2/Werkzeug password hash
    Client->>API: POST /login (HTTP Basic Auth)
    API-->>Client: HS256 JWT (30-min expiry)
    Client->>API: POST /api/message (x-access-tokens: JWT)
    API->>Redis: Enqueue message job (result_ttl=604800s)
    API-->>Client: 201 Created (/api/message/<job_id>)
    Client->>API: GET /api/message/<job_id> (x-access-tokens: JWT)
    API->>Redis: Fetch job result
    API-->>Client: 200 OK / 202 Pending / 404 Expired
```

## Requirements

- Python 3.11+
- Redis server (or Docker Compose)

## Configuration

Copy `.env.example` to `.env` and set your environment variables:

```bash
cp .env.example .env
```

- `SECRET_KEY`: Random secret used to sign JWT tokens
- `DATABASE_URL`: SQLAlchemy database URI (defaults to local SQLite `app/database.db`)
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`: Redis connection settings

## Running Locally

```bash
pip install -r requirements.txt
flask --app app.main run
# In a separate terminal:
rq worker
```

## Running with Docker Compose

```bash
docker compose up --build
```

## API Endpoints

### `POST /register`

Register a new user (`password` must be at least 8 characters).

```json
{"name": "alice", "password": "strong-password"}
```

Response (`201`):

```json
{"message": "registered successfully"}
```

### `POST /login` (also supports `GET /login`)

Authenticate with HTTP Basic Auth (`username:password`) to receive a 30-minute HS256 JWT.

Response (`200`):

```json
{"token": "<jwt>"}
```

### `POST /api/message`

Create an ephemeral message (TTL: 7 days). Requires `x-access-tokens: <jwt>`.

```json
{"Message": "Secret text"}
```

Response (`201`):

```json
{"url": "/api/message/<job_id>"}
```

### `GET /api/message/<job_id>`

Retrieve a message by its ID. Requires `x-access-tokens: <jwt>`.

- `200`: `{"message": ["Secret text"]}`
- `202`: `{"status": "pending"}`
- `404`: Message not found or expired

## Sample Client & Quick `curl` Walkthrough

```bash
# 1. Register a user
curl -s -X POST http://127.0.0.1:5000/register \
  -H "Content-Type: application/json" \
  -d '{"name": "alice", "password": "strong-password"}'

# 2. Obtain a JWT
TOKEN=$(curl -s -u alice:strong-password http://127.0.0.1:5000/login | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])")

# 3. Store an ephemeral message
curl -s -X POST http://127.0.0.1:5000/api/message \
  -H "Content-Type: application/json" \
  -H "x-access-tokens: $TOKEN" \
  -d '{"Message": "Secret text"}'
```

- Sample Python client: [Client/client.py](Client/client.py)
- Run unit tests:
  ```bash
  pytest -v
  ```

## License

[MIT](LICENSE)
