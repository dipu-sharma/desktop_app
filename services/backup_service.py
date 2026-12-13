import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from typing import Any, Dict, Optional

import sqlcipher3.dbapi2 as sqlite3_cipher

from db_config import get_backup_password, get_base_path, get_connection
from services.db_helpers import execute_query, fetch_one

GDRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.file"]
DEFAULT_GDRIVE_FOLDER = "DS_APP Backups"
DEFAULT_BACKUP_EXTENSION = ".dsbkp"


def normalize_backup_extension(ext: str) -> str:
    """Normalize and validate a custom backup file extension (e.g., '.dsbkp')."""
    cleaned = (ext or "").strip().lstrip(".")
    if not cleaned:
        return DEFAULT_BACKUP_EXTENSION
    if not re.fullmatch(r"[A-Za-z0-9_]{1,12}", cleaned):
        raise ValueError("Extension must be 1-12 letters, numbers, or underscores (e.g. .dsbkp).")
    return f".{cleaned.lower()}"


def get_backup_extension() -> str:
    """Return configured backup file extension from app_settings (default '.dsbkp')."""
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'backup_extension'")
    if row and row.get("value"):
        try:
            return normalize_backup_extension(row["value"])
        except ValueError:
            pass
    return DEFAULT_BACKUP_EXTENSION


def save_backup_extension(ext: str) -> str:
    """Validate and save custom backup file extension to app_settings."""
    normalized = normalize_backup_extension(ext)
    execute_query(
        "INSERT INTO app_settings (key, value) VALUES ('backup_extension', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (normalized,),
    )
    return normalized


def is_gdrive_available() -> bool:
    """Return True if Google Drive API libraries are installed."""
    try:
        import google.oauth2.credentials  # noqa: F401
        import google_auth_oauthlib.flow  # noqa: F401
        import googleapiclient.discovery  # noqa: F401
        return True
    except Exception:
        return False


def get_gdrive_credentials_path() -> str:
    return os.path.join(get_base_path(), "gdrive_credentials.json")


def get_gdrive_token_path() -> str:
    return os.path.join(get_base_path(), "gdrive_token.json")


def create_encrypted_backup_file(dest_dir: str, extension: Optional[str] = None) -> str:
    """Create an encrypted SQLCipher backup of the active database in dest_dir."""
    os.makedirs(dest_dir, exist_ok=True)
    ext = normalize_backup_extension(extension) if extension is not None else get_backup_extension()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    final_backup_path = os.path.join(dest_dir, f"ds_app_backup_{timestamp}{ext}")
    temp_encrypted_db_path = os.path.join(dest_dir, f"temp_encrypted_{timestamp}{ext}")

    backup_password = get_backup_password()
    safe_password = backup_password.replace("'", "''")
    safe_temp_path = temp_encrypted_db_path.replace("'", "''")

    src_conn = get_connection()
    try:
        src_conn.commit()
        src_conn.execute(f"ATTACH DATABASE '{safe_temp_path}' AS backup_db KEY '{safe_password}';")
        src_conn.execute("SELECT sqlcipher_export('backup_db');")
        src_conn.execute("DETACH DATABASE backup_db;")
    finally:
        src_conn.close()

    shutil.move(temp_encrypted_db_path, final_backup_path)
    return final_backup_path


def save_gdrive_credentials_file(source_path: str) -> str:
    """Validate and copy a Google OAuth desktop client JSON file into app data."""
    if not source_path or not os.path.exists(source_path):
        raise FileNotFoundError("Selected credentials file does not exist.")
    with open(source_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or ("installed" not in data and "web" not in data):
        raise ValueError("Invalid Google OAuth credentials JSON (expected 'installed' or 'web' client config).")
    dest = get_gdrive_credentials_path()
    shutil.copyfile(source_path, dest)
    return dest


def _load_gdrive_credentials(interactive: bool = False):
    """Load, refresh, or interactively authorize Google Drive OAuth credentials."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    token_path = get_gdrive_token_path()
    creds_path = get_gdrive_credentials_path()
    creds = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, GDRIVE_SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())
        return creds

    if not interactive:
        return None

    if not os.path.exists(creds_path):
        raise FileNotFoundError("Google Drive OAuth credentials.json is not configured yet.")

    flow = InstalledAppFlow.from_client_secrets_file(creds_path, GDRIVE_SCOPES)
    creds = flow.run_local_server(port=0)
    with open(token_path, "w", encoding="utf-8") as token_file:
        token_file.write(creds.to_json())
    return creds


def connect_gdrive() -> bool:
    """Run OAuth sign-in flow and persist token."""
    creds = _load_gdrive_credentials(interactive=True)
    return bool(creds and creds.valid)


def disconnect_gdrive() -> None:
    """Remove saved Google Drive OAuth token."""
    token_path = get_gdrive_token_path()
    if os.path.exists(token_path):
        os.remove(token_path)


def _get_or_create_drive_folder(service, folder_name: str) -> str:
    safe_name = folder_name.replace("'", "\\'")
    query = f"name = '{safe_name}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    res = service.files().list(q=query, spaces="drive", fields="files(id, name)", pageSize=1).execute()
    files = res.get("files", [])
    if files:
        return files[0]["id"]
    meta = {"name": folder_name, "mimeType": "application/vnd.google-apps.folder"}
    created = service.files().create(body=meta, fields="id").execute()
    return created["id"]


def upload_backup_to_gdrive(folder_name: str = DEFAULT_GDRIVE_FOLDER) -> Dict[str, str]:
    """Create an encrypted DB backup and upload it to Google Drive."""
    if not is_gdrive_available():
        raise RuntimeError("Google Drive packages are not installed.")

    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = _load_gdrive_credentials(interactive=True)
    service = build("drive", "v3", credentials=creds)
    folder_id = _get_or_create_drive_folder(service, folder_name)

    with tempfile.TemporaryDirectory() as tmp_dir:
        backup_path = create_encrypted_backup_file(tmp_dir)
        file_name = os.path.basename(backup_path)
        media = MediaFileUpload(backup_path, mimetype="application/octet-stream", resumable=True)
        uploaded = service.files().create(
            body={"name": file_name, "parents": [folder_id]},
            media_body=media,
            fields="id, name",
        ).execute()

    ts = datetime.now().strftime("%Y-%m-%d %I:%M %p")
    execute_query(
        "INSERT INTO app_settings (key, value) VALUES ('last_gdrive_backup', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (f"{uploaded.get('name', file_name)} ({ts})",),
    )
    return {
        "file_id": uploaded.get("id", ""),
        "file_name": uploaded.get("name", file_name),
        "folder_id": folder_id,
        "timestamp": ts,
    }


def get_gdrive_status() -> Dict[str, Any]:
    """Return current Google Drive backup configuration and connection status."""
    creds_path = get_gdrive_credentials_path()
    token_path = get_gdrive_token_path()
    row = fetch_one("SELECT value FROM app_settings WHERE key = 'last_gdrive_backup'")
    last_backup: Optional[str] = row["value"] if row and row.get("value") else None
    return {
        "available": is_gdrive_available(),
        "has_credentials": os.path.exists(creds_path),
        "connected": os.path.exists(token_path),
        "credentials_path": creds_path,
        "token_path": token_path,
        "folder_name": DEFAULT_GDRIVE_FOLDER,
        "last_backup": last_backup,
        "backup_extension": get_backup_extension(),
    }
