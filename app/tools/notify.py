import os
import requests

PUSHOVER_URL = "https://api.pushover.net/1/messages.json"

def push(text: str) -> None:
    token = os.getenv("PUSHOVER_TOKEN")
    user = os.getenv("PUSHOVER_USER")
    if not token or not user:
        # Notification is optional for local dev; don't crash app
        print("[notify] Missing PUSHOVER_TOKEN or PUSHOVER_USER. Skipping push.")
        return

    requests.post(
        PUSHOVER_URL,
        data={"token": token, "user": user, "message": text},
        timeout=10,
    )