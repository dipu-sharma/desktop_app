import hashlib
import hmac
import os
from datetime import datetime
from typing import Optional
from services.db_helpers import fetch_one, execute_query

TRIAL_DAYS = 7


def is_password_hashed(stored_password: str) -> bool:
    """Return True if the stored password uses the scrypt$<salt>$<hash> format."""
    if not stored_password or not isinstance(stored_password, str):
        return False
    parts = stored_password.split("$")
    return len(parts) == 3 and parts[0] == "scrypt"


def hash_password(password: str) -> str:
    """Hash a plaintext password using scrypt with a random 16-byte salt."""
    salt = os.urandom(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_password: str) -> bool:
    """Verify a plaintext password against a scrypt hash or legacy plaintext value."""
    if not stored_password:
        return False
    if is_password_hashed(stored_password):
        try:
            _, salt_hex, hash_hex = stored_password.split("$")
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
            actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
            return hmac.compare_digest(actual, expected)
        except Exception:
            return False
    return hmac.compare_digest(password, stored_password)


def get_install_date() -> Optional[datetime]:
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'install_date'")
    if row:
        return datetime.strptime(row["value"], "%Y-%m-%d %H:%M:%S")
    return None


def set_install_date_if_not_exists():
    if get_install_date() is None:
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        execute_query(
            "INSERT INTO app_settings (key, value) VALUES ('install_date', ?)",
            (current_time,),
        )


def is_trial_expired() -> bool:
    install_date = get_install_date()
    if install_date:
        return (datetime.now() - install_date).days >= TRIAL_DAYS
    return False


def get_remaining_trial_days() -> int:
    install_date = get_install_date()
    if install_date:
        return max(0, TRIAL_DAYS - (datetime.now() - install_date).days)
    return TRIAL_DAYS
