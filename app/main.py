import os
import time
import threading
from typing import Optional, Dict
from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from httpx import HTTPStatusError

from app.deepl_client import DeepLClient
from app.storage import save_upload, save_translated, cleanup_translated_files

app = FastAPI()

# Mount static assets
app.mount("/assets", StaticFiles(directory="app/templates/assets"), name="assets")

templates = Jinja2Templates(directory="app/templates")
client = DeepLClient()
DEFAULT_LANG = os.getenv("TARGET_LANG", "EL")

TRANSLATED_DIR = "/app/storage/translated"
os.makedirs(TRANSLATED_DIR, exist_ok=True)

JOBS: Dict[str, Dict] = {}
CLEANUP_LAST_RUN = {"ts": None}
ps_start = time.time()

DEMO_MODE = os.getenv("DEMO", "false").lower() == "true"

# --- Asset versioning based on file modification times ---
def get_file_version(path: str) -> str:
    try:
        return str(int(os.path.getmtime(path)))
    except Exception:
        return str(int(time.time()))

STYLE_VERSION = get_file_version("app/templates/assets/style.css")
SCRIPT_VERSION = get_file_version("app/templates/assets/script.js")


@app.on_event("startup")
def schedule_cleanup():
    def loop():
        while True:
            cleanup_translated_files()
            CLEANUP_LAST_RUN["ts"] = time.time()
            time.sleep(3600)
    t = threading.Thread(target=loop, daemon=True)
    t.start()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": int(time.time() - ps_start),
        "cleanup_last_run": CLEANUP_LAST_RUN["ts"],
        "jobs_cached": len(JOBS),
        "demo_mode": DEMO_MODE,
        "style_version": STYLE_VERSION,
        "script_version": SCRIPT_VERSION,
    }


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    usage = {}
    try:
        usage = client.get_usage()
    except Exception as e:
        print(f"[DEEPL ERROR] Could not fetch usage: {e}")
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "usage": usage,
            "style_version": STYLE_VERSION,
            "script_version": SCRIPT_VERSION,
        }
    )


@app.post("/translate-ui")
async def translate_ui(
    request: Request,
    document: UploadFile = File(...),
    target_lang: Optional[str] = Form(None)
):
    lang = target_lang or DEFAULT_LANG
    file_bytes = await document.read()
    src_path = save_upload(file_bytes, document.filename)

    if DEMO_MODE:
        doc_id = f"demo-{int(time.time())}"
        JOBS[doc_id] = {
            "key": "demo-key",
            "filename": document.filename,
            "lang": lang,
            "status": "queued",
            "local_path": src_path
        }
        return RedirectResponse(url=f"/status-ui/{doc_id}", status_code=303)
    else:
        doc_id, doc_key = client.upload_document(src_path, lang, document.filename)
        JOBS[doc_id] = {
            "key": doc_key,
            "filename": document.filename,
            "lang": lang,
            "status": "uploaded",
            "local_path": None
        }
        return RedirectResponse(url=f"/status-ui/{doc_id}", status_code=303)


@app.get("/status-ui/{document_id}", response_class=HTMLResponse)
def status_ui(request: Request, document_id: str):
    job = JOBS.get(document_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown document_id")

    download_url = None
    friendly_status = "queued"
    document_name = job["filename"]
    character_count = None

    if DEMO_MODE:
        if job["status"] == "queued":
            time.sleep(10)
            filename = f"{os.path.splitext(job['filename'])[0]}_{job['lang']}_demo_translated{os.path.splitext(job['filename'])[1]}"
            with open(job["local_path"], "rb") as f:
                content = f.read()
            local_path = save_translated(content, filename)
            job["local_path"] = local_path
            job["status"] = "done"
            friendly_status = "Translation complete! (demo mode)"
            download_url = f"/download/{document_id}"
            character_count = len(content.decode(errors="ignore"))
        elif job["status"] == "done":
            friendly_status = "Translation complete! (demo mode)"
            download_url = f"/download/{document_id}"
            character_count = 0
    else:
        st = client.get_status(document_id, job["key"])
        job.update(st)

        status_map = {
            "queued": "Please wait… your document is in the queue.",
            "translating": "Translating… hang tight!",
            "done": "Translation complete! 🎉",
            "error": "Something went wrong during translation."
        }
        friendly_status = status_map.get(st.get("status"), st.get("status"))

        if st.get("status") == "done":
            if not job.get("local_path"):
                try:
                    content = client.download_document(document_id, job["key"])
                    filename = f"{os.path.splitext(job['filename'])[0]}_{job['lang']}{os.path.splitext(job['filename'])[1]}"
                    local_path = save_translated(content, filename)
                    job["local_path"] = local_path
                    download_url = f"/download/{document_id}"
                    usage = client.get_usage()
                    character_count = usage.get("character_count")
                except HTTPStatusError as e:
                    if e.response.status_code == 456:
                        job["status"] = "error"
                        usage = {}
                        try:
                            usage = client.get_usage()
                        except Exception as ue:
                            print(f"[DEEPL ERROR] Could not fetch usage: {ue}")
                        if usage:
                            cc = usage.get("character_count")
                            cl = usage.get("character_limit")
                            friendly_status = (
                                f"DeepL reported an unrecoverable error (456). "
                                f"You may have exceeded the maximum allowed character limit. "
                                f"Usage: {cc}/{cl}"
                            )
                        else:
                            friendly_status = (
                                "DeepL reported an unrecoverable error (456). "
                                "The document could not be translated."
                            )
                        print(f"[DEEPL ERROR] 456 for document {job['filename']} (id={document_id})")
                    else:
                        print(f"[DEEPL ERROR] {e.response.status_code} for document {job['filename']} (id={document_id})")
                        raise

    usage = {}
    try:
        usage = client.get_usage()
    except Exception as e:
        print(f"[DEEPL ERROR] Could not fetch usage: {e}")

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "result": {
                "status": friendly_status,
                "download_url": download_url,
                "document_id": document_id,
                "document_name": document_name,
                "character_count": character_count
            },
            "usage": usage,
            "style_version": STYLE_VERSION,
            "script_version": SCRIPT_VERSION,
        }
    )


@app.get("/download/{document_id}")
def download(document_id: str):
    job = JOBS.get(document_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown document_id")
    if not job.get("local_path"):
        raise HTTPException(status_code=404, detail="Translated file not cached")
    return FileResponse(
        job["local_path"],
        media_type="application/octet-stream",
        filename=os.path.basename(job["local_path"])
    )


@app.get("/usage-ui", response_class=HTMLResponse)
def usage_ui(request: Request):
    usage = {}
    try:
        usage = client.get_usage()
    except Exception as e:
        print(f"[DEEPL ERROR] Could not fetch usage: {e}")
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "result": {
                "status": (
                    f"DeepL usage: {usage.get('character_count', '?')}/"
                    f"{usage.get('character_limit', '?')} characters, "
                    f"{usage.get('document_count', '?')}/"
                    f"{usage.get('document_limit', '?')} documents"
                ),
                "download_url": None,
                "document_id": None
            },
            "usage": usage,
            "style_version": STYLE_VERSION,
            "script_version": SCRIPT_VERSION,
        }
    )
