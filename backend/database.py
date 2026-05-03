import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

DB_FILE = Path(__file__).resolve().parent / "health_data.json"


def load_db():
    """Load JSON database from file."""
    if not DB_FILE.exists():
        return {}
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}


def save_db(data):
    """Save JSON database to file."""
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _normalize_username(username: str) -> str:
    return username.strip().lower()


def _ensure_schema(db):
    if "users" not in db or not isinstance(db["users"], dict):
        db["users"] = {}

    index = db.get("username_index")
    if not isinstance(index, dict):
        index = {}

    for user_id, user in db["users"].items():
        username = str(user.get("username", "")).strip()
        if not username:
            continue

        if "readings" not in user or not isinstance(user["readings"], dict):
            user["readings"] = {"vitals": []}
        if "vitals" not in user["readings"] or not isinstance(user["readings"]["vitals"], list):
            user["readings"]["vitals"] = []

        uname_norm = _normalize_username(username)
        if uname_norm and uname_norm not in index:
            index[uname_norm] = user_id

    db["username_index"] = index
    return db


def username_exists(username: str) -> bool:
    db = _ensure_schema(load_db())
    uname_norm = _normalize_username(username)
    return bool(uname_norm and uname_norm in db.get("username_index", {}))


def create_user_account(username: str, password: str):
    """Create account with unique username and hashed password.

    Returns (ok, result) where result is user_id on success or error message.
    """
    clean_username = username.strip()
    uname_norm = _normalize_username(clean_username)

    if not clean_username or len(clean_username) < 3 or len(clean_username) > 100:
        return False, "Username must be 3 to 100 characters"

    if not password or len(password) < 6 or len(password) > 200:
        return False, "Password must be 6 to 200 characters"

    db = _ensure_schema(load_db())
    if uname_norm in db["username_index"]:
        return False, "Username already exists"

    user_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    db["users"][user_id] = {
        "username": clean_username,
        "username_normalized": uname_norm,
        "password_hash": generate_password_hash(password),
        "created_at": datetime.now().isoformat(),
        "readings": {"vitals": []},
    }
    db["username_index"][uname_norm] = user_id
    save_db(db)
    return True, user_id


def authenticate_user(username: str, password: str):
    """Authenticate by username/password.

    Returns (ok, result) where result is user_id on success or error message.
    """
    uname_norm = _normalize_username(username)
    if not uname_norm:
        return False, "Username is required"

    db = _ensure_schema(load_db())
    user_id = db.get("username_index", {}).get(uname_norm)
    if not user_id:
        return False, "Invalid username or password"

    user = db["users"].get(user_id)
    if not user:
        return False, "Invalid username or password"

    password_hash = user.get("password_hash")
    if not password_hash:
        return False, "This account has no password set. Please sign up again with a new username."

    if not check_password_hash(password_hash, password):
        return False, "Invalid username or password"

    return True, user_id


def get_user_by_username(username: str):
    db = _ensure_schema(load_db())
    uname_norm = _normalize_username(username)
    user_id = db.get("username_index", {}).get(uname_norm)
    if not user_id:
        return None
    return db["users"].get(user_id)


def create_user(username: str) -> str:
    """Create new user entry. Returns user_id."""
    db = _ensure_schema(load_db())
    user_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    db["users"][user_id] = {
        "username": username,
        "created_at": datetime.now().isoformat(),
        "readings": {
            "vitals": []
        }
    }
    
    save_db(db)
    return user_id


def add_reading(
    user_id: str,
    heart_rate: Optional[int],
    spo2: Optional[int],
    temperature_c: Optional[float] = None,
):
    """Add a single reading to user's history."""
    db = _ensure_schema(load_db())

    if "users" not in db or user_id not in db["users"]:
        return False
    
    reading = {
        "timestamp": datetime.now().isoformat(),
        "heart_rate": heart_rate,
        "spo2": spo2,
        "temperature_c": temperature_c,
    }
    
    db["users"][user_id]["readings"]["vitals"].append(reading)
    
    save_db(db)
    return True


def get_user(user_id: str):
    """Get user data by ID."""
    db = _ensure_schema(load_db())
    if "users" not in db or user_id not in db["users"]:
        return None
    return db["users"][user_id]


def get_user_readings(user_id: str):
    user = get_user(user_id)
    if not user:
        return []
    readings = user.get("readings", {}).get("vitals", [])
    return readings if isinstance(readings, list) else []


def _safe_avg(values):
    filtered = [value for value in values if isinstance(value, (int, float))]
    if not filtered:
        return None
    return round(sum(filtered) / len(filtered), 1)


def summarize_user_readings(user_id: str):
    readings = get_user_readings(user_id)
    if not readings:
        return {
            "count": 0,
            "latest": None,
            "heart_rate": {"min": None, "max": None, "avg": None},
            "spo2": {"min": None, "max": None, "avg": None},
            "temperature_c": {"min": None, "max": None, "avg": None},
            "status": "no_readings",
        }

    hr_values = [entry.get("heart_rate") for entry in readings]
    spo2_values = [entry.get("spo2") for entry in readings]
    temp_values = [entry.get("temperature_c") for entry in readings]

    def _stats(values):
        numeric = [value for value in values if isinstance(value, (int, float))]
        if not numeric:
            return {"min": None, "max": None, "avg": None}
        return {
            "min": min(numeric),
            "max": max(numeric),
            "avg": _safe_avg(numeric),
        }

    latest = readings[-1]
    return {
        "count": len(readings),
        "latest": latest,
        "heart_rate": _stats(hr_values),
        "spo2": _stats(spo2_values),
        "temperature_c": _stats(temp_values),
        "status": "ok",
    }


def get_user_dashboard_data(user_id: str):
    user = get_user(user_id)
    if not user:
        return None

    readings = get_user_readings(user_id)
    return {
        "user_id": user_id,
        "username": user.get("username"),
        "created_at": user.get("created_at"),
        "readings": readings,
        "summary": summarize_user_readings(user_id),
    }


def get_all_users():
    """Get all users."""
    db = _ensure_schema(load_db())
    return db.get("users", {})


def delete_user(user_id: str):
    """Delete user and all their data."""
    db = _ensure_schema(load_db())
    if "users" in db and user_id in db["users"]:
        username = str(db["users"][user_id].get("username", "")).strip()
        uname_norm = _normalize_username(username)
        del db["users"][user_id]
        if uname_norm in db.get("username_index", {}) and db["username_index"][uname_norm] == user_id:
            del db["username_index"][uname_norm]
        save_db(db)
        return True
    return False
