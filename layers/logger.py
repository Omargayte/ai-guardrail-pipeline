import os
import json
from datetime import datetime

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "pipeline_events.jsonl")

def log_event(event: dict) -> None:
    os.makedirs(LOG_DIR, exist_ok=True)
    record = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        **event,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
