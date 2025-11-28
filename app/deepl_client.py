import os
import httpx
from typing import Optional

DEEPL_DOC_BASE = "https://api-free.deepl.com/v2/document"  # or api.deepl.com if Pro
DEEPL_API_BASE = "https://api-free.deepl.com/v2"           # general API base
AUTH_KEY = os.getenv("DEEPL_AUTH_KEY")

class DeepLClient:
    def __init__(self, auth_key: Optional[str] = None):
        self.auth_key = auth_key or AUTH_KEY
        if not self.auth_key:
            raise RuntimeError("DEEPL_AUTH_KEY not set")
        self.client = httpx.Client(timeout=60)
        self.headers = {"Authorization": f"DeepL-Auth-Key {self.auth_key}"}

    def upload_document(self, file_path: str, target_lang: str, filename: str):
        files = {"file": (filename, open(file_path, "rb"), "application/octet-stream")}
        data = {"target_lang": target_lang}
        r = self.client.post(DEEPL_DOC_BASE, headers=self.headers, data=data, files=files)
        r.raise_for_status()
        payload = r.json()
        return payload["document_id"], payload["document_key"]

    def get_status(self, document_id: str, document_key: str):
        params = {"document_key": document_key}
        r = self.client.get(f"{DEEPL_DOC_BASE}/{document_id}", headers=self.headers, params=params)
        r.raise_for_status()
        return r.json()

    def download_document(self, document_id: str, document_key: str) -> bytes:
        params = {"document_key": document_key}
        r = self.client.get(f"{DEEPL_DOC_BASE}/{document_id}/result", headers=self.headers, params=params)
        r.raise_for_status()
        return r.content

    def get_usage(self) -> dict:
        """Retrieve current character/document usage from DeepL API."""
        r = self.client.get(f"{DEEPL_API_BASE}/usage", headers=self.headers)
        r.raise_for_status()
        return r.json()
