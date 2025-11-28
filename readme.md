---

```markdown
# DeepL Document Translator (FastAPI + Docker)

A lightweight web service and UI for translating documents using the [DeepL API](https://www.deepl.com/docs-api).  
Built with **FastAPI**, packaged in **Docker**, and includes a simple drag‑and‑drop frontend.

---

## 🚀 Features
- Upload documents (DOCX, PPTX, PDF, etc.) via web UI
- Translate into multiple target languages (default: Greek `EL`)
- Track translation status and download results
- Automatic cleanup of translated files based on retention policy
- Health check and usage endpoints
- Dockerized for easy deployment

---

## 📂 Project Structure

```
deepl/
├── docker-compose.yml
├── Dockerfile
├── .env
├── storage/                # host-mounted volume
│   ├── uploads/            # uploaded source files
│   └── translated/         # translated output files
└── app/
    ├── requirements.txt
    ├── storage.py
    ├── deepl_client.py
    ├── main.py
    └── templates/
        └── index.html
```

---

## ⚙️ Configuration

Set environment variables in `.env`:

```env
DEEPL_AUTH_KEY=your_deepl_auth_key_here
TARGET_LANG=EL
TRANSLATED_DOC_RETENTION=7d
PORT=8080
```

- `DEEPL_AUTH_KEY` → your personal DeepL API key  
- `TARGET_LANG` → default language (ISO code)  
- `TRANSLATED_DOC_RETENTION` → cleanup policy (`24h`, `7d`, `3m`, or `0` to disable)  
- `PORT` → service port  

---

## 🐳 Running with Docker Compose

```bash
cd deepl
docker-compose up --build -d
```

This will:
- Build the image from `Dockerfile`
- Mount `storage/` for uploads and translations
- Expose the app on `http://localhost:8080`

---

## 🌐 Endpoints

- **UI** → `http://localhost:8080/`
- **Translate (UI)** → `/translate-ui`
- **Status (UI)** → `/status-ui/{document_id}`
- **Download** → `/download/{document_id}`
- **Usage (UI)** → `/usage-ui`
- **Health check** → `/health`

---

## 🖥️ Frontend

The web UI (`index.html`) supports:
- Drag & drop file upload
- Language selection
- Auto-refresh until translation is ready
- Download button for translated file

---

## 🧹 Cleanup

Translated files are automatically deleted based on `TRANSLATED_DOC_RETENTION`.  
Set to `0` to disable cleanup.

---

## 📦 Dependencies

Defined in `app/requirements.txt`:
- `fastapi`
- `uvicorn`
- `httpx`
- `jinja2`

---

## 🔒 Notes
- Requires a valid DeepL API key (`DEEPL_AUTH_KEY`)
- Free API has limits (character/document quotas)
- For production, consider HTTPS and reverse proxy (e.g., Nginx)

---

## 🛠️ Deployment Guide (Ubuntu 22.04+)

Follow these steps to deploy on an Ubuntu server:

1. **Install Docker & Docker Compose**
   ```bash
   sudo apt update
   sudo apt install -y docker.io docker-compose
   sudo systemctl enable docker --now
   ```

2. **Clone your project**
   ```bash
   cd /home/ubuntu/docker
   git clone <your-repo-url> deepl
   cd deepl
   ```

3. **Set environment variables**
   - Edit `.env` and add your DeepL API key:
     ```bash
     nano .env
     ```

4. **Build and run the service**
   ```bash
   docker-compose up --build -d
   ```

5. **Check logs**
   ```bash
   docker logs -f deepl
   ```

6. **Access the app**
   - Open in browser: `http://<your-server-ip>:8080`

7. **Optional: Restart service**
   ```bash
   docker-compose restart
   ```

8. **Optional: Stop service**
   ```bash
   docker-compose down
   ```

---

✅ With this guide, you can set up and run your DeepL translator service on Ubuntu quickly.  

Would you like me to also add a **section on reverse proxy with Nginx + SSL (Let’s Encrypt)** so you can serve it securely over HTTPS?

