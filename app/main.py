"""Ephemeral Messaging REST API."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
import uuid

from flask import abort, jsonify, make_response, request
import jwt
from rq import Queue
from rq.job import Job
from werkzeug.security import check_password_hash, generate_password_hash

from app import app, db, limiter
from app.model.user import Users
from .redis_resc import redis_conn

MESSAGE_TTL_SECONDS = 604800  # 7 days

with app.app_context():
    db.create_all()


@app.errorhandler(404)
def resource_not_found(exception):
    """Return 404 errors as JSON."""
    return jsonify(error=str(exception)), 404


def token_required(fn):
    """Validate JWT provided in the x-access-tokens request header."""

    @wraps(fn)
    def decorator(*args, **kwargs):
        token = request.headers.get("x-access-tokens")
        if not token:
            return jsonify({"message": "A valid token is missing"}), 401

        try:
            data = jwt.decode(
                token,
                app.config["SECRET_KEY"],
                algorithms=["HS256"],
            )
            current_user = Users.query.filter_by(public_id=data["public_id"]).first()
        except Exception:
            return jsonify({"message": "Token is invalid or expired"}), 401

        if current_user is None:
            return jsonify({"message": "User not found"}), 401

        return fn(current_user, *args, **kwargs)

    return decorator


@app.route("/register", methods=["POST"])
@limiter.limit("20 per minute")
def signup_user():
    """Register a new user account."""
    data = request.get_json(silent=True) or {}
    username = data.get("name")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "Please provide a valid non-null name and password"}), 400
    if len(str(password)) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    if Users.find_by_username(str(username)) is not None:
        return jsonify({"message": "Registration failed: user already exists"}), 409

    hashed_password = generate_password_hash(str(password))
    new_user = Users(
        public_id=str(uuid.uuid4()),
        name=str(username),
        password=hashed_password,
        admin=False,
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": "registered successfully"}), 201


@app.route("/login", methods=["GET", "POST"])
@limiter.limit("20 per minute")
def login_user():
    """Authenticate a user via HTTP Basic Auth and issue a 30-minute JWT."""
    auth = request.authorization
    if not auth or not auth.username or not auth.password:
        return make_response(
            jsonify({"message": "Could not verify credentials"}),
            401,
            {"WWW-Authenticate": 'Basic realm="Login required"'},
        )

    user = Users.find_by_username(auth.username)
    if user is None or not check_password_hash(user.password, auth.password):
        return jsonify({"message": "Wrong name or password"}), 401

    payload = {
        "public_id": user.public_id,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    token = jwt.encode(payload, app.config["SECRET_KEY"], algorithm="HS256")
    if isinstance(token, bytes):
        token = token.decode("utf-8")

    return jsonify({"token": token}), 200


@app.route("/")
def home():
    """Health check endpoint."""
    return "Running!"


def store_message(message: str) -> list[str]:
    """RQ worker task payload that stores the message in Redis for its TTL."""
    return [message]


@app.route("/api/message", methods=["POST"])
@limiter.limit("20 per minute")
@token_required
def add_message(_current_user):
    """Store an ephemeral message in Redis and return its retrieval URL."""
    data = request.get_json(silent=True) or {}
    raw_message = data.get("Message")
    if raw_message is None or str(raw_message).strip() == "":
        return jsonify({"error": "Please provide a valid non-empty Message"}), 400

    q = Queue(connection=redis_conn)
    job = q.enqueue(
        store_message,
        str(raw_message),
        result_ttl=MESSAGE_TTL_SECONDS,
    )
    return jsonify({"url": f"/api/message/{job.get_id()}"}), 201


@app.route("/api/message/<job_key>", methods=["GET"])
@limiter.limit("20 per minute")
@token_required
def get_message(_current_user, job_key: str):
    """Retrieve a stored message by its job ID."""
    try:
        job = Job.fetch(str(job_key), connection=redis_conn)
    except Exception as exception:
        abort(404, description=str(exception))

    if job.is_finished:
        return jsonify({"message": job.result}), 200
    return jsonify({"status": "pending"}), 202


if __name__ == "__main__":
    app.run(debug=False)
