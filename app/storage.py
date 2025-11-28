import os
import re
import time

BASE_DIR = "/app/storage"
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
TRANSLATED_DIR = os.path.join(BASE_DIR, "translated")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(TRANSLATED_DIR, exist_ok=True)

def save_upload(content: bytes, filename: str) -> str:
    path = os.path.join(UPLOAD_DIR, filename)
    try:
        with open(path, "wb") as f:
            f.write(content)
        print(f"[SAVE] Uploaded file saved to {path} ({len(content)} bytes)")
    except Exception as e:
        print(f"[ERROR] Failed to save upload {filename}: {e}")
    return path

def save_translated(content: bytes, filename: str) -> str:
    path = os.path.join(TRANSLATED_DIR, filename)
    try:
        with open(path, "wb") as f:
            f.write(content)
        print(f"[SAVE] Translated file saved to {path} ({len(content)} bytes)")
    except Exception as e:
        print(f"[ERROR] Failed to save translated {filename}: {e}")
    return path

def parse_retention(value: str) -> int:
    """
    Parse values like '7h', '24h', '7d', '3m' into seconds.
    If value == '0', return 0 (never delete).
    """
    if not value or value == "0":
        return 0
    match = re.match(r"(\d+)([hdm])", value)
    if not match:
        print(f"[WARN] Invalid retention value '{value}', skipping cleanup")
        return 0
    num, unit = match.groups()
    num = int(num)
    if unit == "h":
        return num * 3600
    if unit == "d":
        return num * 86400
    if unit == "m":
        return num * 2592000  # approx 30 days
    return 0

def cleanup_translated_files():
    retention_str = os.getenv("TRANSLATED_DOC_RETENTION", "0")
    retention = parse_retention(retention_str)
    if retention == 0:
        print("[CLEANUP] Retention set to 0 (never delete). Skipping cleanup.")
        return
    now = time.time()
    for fname in os.listdir(TRANSLATED_DIR):
        path = os.path.join(TRANSLATED_DIR, fname)
        try:
            mtime = os.path.getmtime(path)
            if now - mtime > retention:
                os.remove(path)
                print(f"[CLEANUP] Deleted {fname} (older than {retention_str})")
        except Exception as e:
            print(f"[ERROR] Cleanup failed for {fname}: {e}")
