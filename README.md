# Ephemeral Messaging REST API

A lightweight Flask + Redis/RQ REST API that lets authenticated users store ephemeral messages for 7 days behind unguessable job IDs.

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

## Sample Client & Tests

- Sample client: [Client/client.py](Client/client.py)
- Run unit tests:
  ```bash
  pytest -v
  ```

## License

[MIT](LICENSE)
