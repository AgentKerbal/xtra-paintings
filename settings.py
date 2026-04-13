# settings.py
import json
import os
from config import SETTINGS_FILE


def load_recent_worlds():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
                return data.get("recent_worlds", [])
        except Exception:
            pass
    return []


def save_recent_worlds(worlds_list):
    with open(SETTINGS_FILE, "w") as f:
        json.dump({"recent_worlds": worlds_list}, f, indent=4)
