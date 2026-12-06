# Local Windows Setup Guide (No Docker / No WSL)

This guide uses a **100% native Windows setup** verified for:
- **Windows 64-bit**
- **Python 3.13.3**
- **Node.js 22.14.0 / npm 10.9.2**
- **SQLite** (built into Python) + **FAISS (`faiss-cpu`)** (local vector index)

No Docker, WSL, or external PostgreSQL installation is required.

---

## 1. Configure Environment Variables

### Backend (`backend/.env`)
```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\backend"
Copy-Item .env.example .env
```

Edit `backend/.env` and update at least:
- `SECRET_KEY`: set a long random string (e.g., 32+ characters)
- `GROQ_API_KEY`: your Groq API key from https://console.groq.com/keys

> **Note:** If `GROQ_API_KEY` is left empty or as the placeholder value, authentication, PDF upload, extraction, and FAISS indexing still work normally; AI chat/comparison/recommendation endpoints will return HTTP `503` with a clear configuration message rather than fabricating answers.

### Frontend (`frontend/.env`)
```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\frontend"
Copy-Item .env.example .env
```

---

## 2. Backend Setup (Python 3.13.3)

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
```

### Standard Installation
```powershell
pip install -r requirements.txt
```

### Lightweight / CPU-Only Laptop Option (Recommended if disk/RAM is limited)
If installing `torch` pulls a large CUDA build, install CPU-only PyTorch first before installing `requirements.txt`:
```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

And if the default embedding model (`sentence-transformers/all-MiniLM-L6-v2`, ~90 MB, 384 dims) is too heavy, you can switch `EMBEDDING_MODEL` in `backend/.env` to `sentence-transformers/paraphrase-MiniLM-L3-v2` (~60 MB, 384 dims).  
**Trade-off:** `paraphrase-MiniLM-L3-v2` downloads faster and uses less RAM, at slightly lower semantic retrieval precision on long technical tables compared to `all-MiniLM-L6-v2`.

---

## 3. Initialize SQLite Database & Verify Python Imports

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\backend"
.\.venv\Scripts\Activate.ps1
python -c "from app.core.database import init_db; init_db(); print('SQLite initialized')"
```

---

## 4. Run Backend Tests

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant"
.\backend\.venv\Scripts\python.exe -m pytest -v
```

---

## 5. Start the Backend Server

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\backend"
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: `http://127.0.0.1:8000/health`
- Interactive API docs (Swagger UI): `http://127.0.0.1:8000/docs`

---

## 6. Frontend Setup, Production Build & Dev Server

Open a second PowerShell window:

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant\frontend"
npm install
npm run build
npm run dev
```

- Local Frontend URL: `http://localhost:5173`
