"""Example CLI client for testing the Ephemeral Messaging REST API."""

import os
import time
import requests

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:5000")


def register(user: str, password: str) -> dict:
    """Register a new user."""
    response = requests.post(
        f"{BASE_URL}/register",
        json={"name": user, "password": password},
        timeout=10,
    )
    return response.json()


def login(user: str, password: str) -> dict:
    """Authenticate and retrieve a JWT."""
    response = requests.post(
        f"{BASE_URL}/login",
        auth=(user, password),
        timeout=10,
    )
    return response.json()


def create_message(message: str, token: str) -> dict:
    """Create a new message and return its URL."""
    response = requests.post(
        f"{BASE_URL}/api/message",
        json={"Message": message},
        headers={"x-access-tokens": token},
        timeout=10,
    )
    return response.json()


def view_message(message_path: str, token: str) -> str:
    """Fetch a stored message by its path."""
    response = requests.get(
        f"{BASE_URL}{message_path}",
        headers={"x-access-tokens": token},
        timeout=10,
    )
    return response.text


if __name__ == "__main__":
    username = os.getenv("DEMO_USER", "demo_user")
    password = os.getenv("DEMO_PASS", "change-me-1234")
    sample_message = "Hello ephemeral message"

    print(register(username, password))
    login_resp = login(username, password)
    jwt_token = login_resp["token"]
    message_url = create_message(sample_message, jwt_token)["url"]
    time.sleep(2)
    print(view_message(message_url, jwt_token))
