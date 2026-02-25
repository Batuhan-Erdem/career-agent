import json
import os
from datetime import datetime
from typing import Any, Dict

LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
LOG_PATH = os.path.join(LOG_DIR, "events.jsonl")

def log_event(event_type: str, payload: Dict[str, Any]) -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    record = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "event_type": event_type,
        "payload": payload,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")