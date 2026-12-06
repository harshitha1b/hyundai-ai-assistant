# Hyundai Automotive AI Assistant

A full-stack, local-first **Retrieval-Augmented Generation (RAG)** application for Hyundai automotive consultation. Built to run natively on **Windows (Python 3.13 + Node.js 22)** using **FastAPI**, **SQLite**, **FAISS**, **PyMuPDF**, **Sentence Transformers**, **Groq Llama**, and **React + Vite + Tailwind CSS**.

---

## Features

- **JWT Authentication & Security**: Registration, login, `bcrypt` password hashing, `HS256` JWT tokens, protected backend endpoints and frontend routes, profile/password updates, and strict per-user data isolation.
- **PDF Brochure Management**: Drag-and-drop upload, PDF header/size validation, SHA-256 duplicate prevention, page-aware extraction via PyMuPDF, chunking with `RecursiveCharacterTextSplitter`, local FAISS vector indexing, status tracking (`Pending`, `Processing`, `Completed`, `Failed`), detail preview, and cascading deletion.
- **Grounded RAG Chatbot**: Vector similarity search via local FAISS (`IndexIDMap2(IndexFlatIP)`), contextual follow-up retrieval, Groq Llama completion, Markdown response formatting, and verifiable citations (`document_name` + `page_number`).
- **Zero Hallucination Guardrail**: Never fabricates vehicle specs, mileage, pricing, or safety ratings; responds with `"I couldn't find this information in the uploaded Hyundai brochures."` when supporting facts are absent.
- **Car Comparisons**: Dedicated `/compare` workspace and `POST /api/chat/compare` endpoint balancing chunks across uploaded Hyundai models (e.g., Alcazar vs Creta, i20 vs Aura) into structured comparison tables.
- **Customer Recommendations**: Dedicated `/recommendations` questionnaire and `POST /api/chat/recommend` endpoint capturing budget, family size, daily usage, fuel type, performance, safety, and technology preferences.

---

## Architecture

```mermaid
flowchart LR
    UI[React + Vite + Tailwind UI] -->|Axios + Bearer JWT| API[FastAPI Backend]
    API -->|Users, Docs, Chunks, Chat History| SQL[(SQLite DB)]
    API -->|PDF Upload| PDF[PyMuPDF + Text Splitter]
    PDF -->|Chunks| EMB[Sentence Transformers all-MiniLM-L6-v2]
    EMB -->|384-d L2-Normalized Vectors| FAISS[(Local FAISS Index)]
    API -->|Query Vector Search| FAISS
    FAISS -->|Top-K Chunks + Page Numbers| LLM[Groq Llama API]
    LLM -->|Grounded Markdown + Citations| UI
```

---

## Technology Stack

- **Frontend**: React 18, Vite, Tailwind CSS, React Router, Axios, Lucide React
- **Backend**: Python 3.13, FastAPI, Pydantic / pydantic-settings, SQLAlchemy 2, `bcrypt`, `python-jose`
- **Database & Vector Search**: SQLite (`hyundai_ai.db`) + local FAISS (`faiss-cpu`) persisted on disk (`backend/vector_store/hyundai.index`)
- **AI & PDF Processing**: PyMuPDF (`pymupdf`), `langchain-text-splitters`, `sentence-transformers` (`all-MiniLM-L6-v2`), Groq API (`openai/gpt-oss-120b`)

---

## Quick Start (Windows PowerShell)

See [SETUP.md](./SETUP.md) for detailed instructions and troubleshooting.

```powershell
# 1. Backend
cd backend
Copy-Item .env.example .env
# Add GROQ_API_KEY and SECRET_KEY to backend/.env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 2. Frontend (new PowerShell window)
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser.

---

## API Endpoints

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | No | Health check |
| `POST` | `/api/auth/register` | No | Register user & return JWT |
| `POST` | `/api/auth/login` | No | Authenticate user & return JWT |
| `GET` | `/api/auth/me` | Yes | Fetch current user profile |
| `PATCH` | `/api/auth/me` | Yes | Update display name or password |
| `POST` | `/api/documents/upload` | Yes | Upload PDF brochure & index in SQLite + FAISS |
| `GET` | `/api/documents` | Yes | List user brochures & processing stats |
| `GET` | `/api/documents/models` | Yes | List completed Hyundai vehicle models |
| `GET` | `/api/documents/{id}` | Yes | Brochure metadata & sample chunks |
| `DELETE` | `/api/documents/{id}` | Yes | Delete brochure, SQLite chunks, FAISS vectors, and PDF |
| `POST` | `/api/chat` | Yes | Grounded RAG conversation turn |
| `POST` | `/api/chat/compare` | Yes | Multi-brochure comparison table |
| `POST` | `/api/chat/recommend` | Yes | Requirement-based Hyundai recommendation |
| `GET` | `/api/conversations` | Yes | List user conversations |
| `GET` | `/api/conversations/{id}/messages` | Yes | Get conversation history |
| `DELETE` | `/api/conversations/{id}` | Yes | Delete conversation & messages |

---

## Testing

```powershell
cd "C:\Users\B Harshitha\.gemini\antigravity\scratch\hyundai-ai-assistant"
.\backend\.venv\Scripts\python.exe -m pytest -v
```

Test suites:
- `tests/test_auth.py`: Registration, duplicate email rejection, login, invalid credentials, JWT protection, profile/password update.
- `tests/test_documents.py`: Real PyMuPDF PDF upload, text extraction, page-numbered chunks, FAISS indexing, duplicate prevention, invalid file rejection, deletion cleanup, and user isolation.
- `tests/test_rag_chat.py`: Vector retrieval, grounded responses with citations and page numbers, unsupported question guardrail, multi-brochure comparison, customer recommendation, and conversation isolation.

---

## Deployment

- **Frontend (Vercel)**: Set Root Directory to `frontend`, Build Command `npm run build`, Output Directory `dist`, and environment variable `VITE_API_BASE_URL` pointing to your backend URL. `frontend/vercel.json` handles SPA routing.
- **Backend (Render)**: Set Root Directory to `backend`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and configure `SECRET_KEY`, `GROQ_API_KEY`, `GROQ_MODEL`, `CORS_ORIGINS`, and persistent disk storage for `hyundai_ai.db`, `vector_store/`, and `uploads/`.

---

## Demo Script
See [DEMO_SCRIPT.md](./DEMO_SCRIPT.md).
