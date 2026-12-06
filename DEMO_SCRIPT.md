# Demonstration Video Script (2–3 Minutes)

**Title:** Hyundai Automotive AI Assistant – Grounded RAG & Multi-Brochure Consultant

## 1. Introduction & Authentication (0:00 – 0:25)
- **Visual:** Open `http://localhost:5173`, register or sign in on the Login page, and land on the Dashboard.
- **Narration:**
  "Hello, this is the Hyundai Automotive AI Assistant built for Cyepro Solutions. It runs natively on FastAPI, SQLite, FAISS local vector search, PyMuPDF, Sentence Transformers, Groq Llama, and React with Tailwind CSS. All routes and user data are protected with bcrypt hashing and JWT authentication."

## 2. PDF Brochure Upload & FAISS Indexing (0:25 – 1:05)
- **Visual:** Open **Brochures**, upload official Hyundai Alcazar, Creta, i20, or Aura PDF brochures, watch status move from `Pending` → `Processing` → `Completed`, and click **Details** to show page counts, chunk counts, and extracted page previews.
- **Narration:**
  "When a PDF brochure is uploaded, the backend validates the file, extracts text page-by-page using PyMuPDF, splits it into overlapping chunks, generates 384-dimensional embeddings with Sentence Transformers, stores metadata in SQLite, and indexes vectors in local FAISS storage."

## 3. Grounded AI Chat & Citations (1:05 – 1:45)
- **Visual:** Open **AI Consultant**, click *"What are the features of Hyundai Alcazar?"*, then ask a follow-up (*"What safety features does it have?"*), and expand a citation badge to inspect the source brochure name, page number, similarity score, and excerpt.
- **Narration:**
  "Every response is retrieved from FAISS, grounded in the uploaded brochure text via Groq Llama, and paired with exact document and page citations."

## 4. Car Comparison & Customer Recommendations (1:45 – 2:30)
- **Visual:** Open **Compare Models**, select `Hyundai Alcazar` and `Hyundai Creta`, and generate the Markdown comparison table. Then open **Recommendations**, enter family size (`Family of 5`), budget, city driving, fuel, safety, and tech preferences, and click **Get Grounded Recommendation**.
- **Narration:**
  "The comparison tool balances retrieval across selected brochures, and the recommendation engine evaluates customer requirements against actual brochure specifications without inventing missing data."

## 5. Unsupported Question Guardrail (2:30 – 2:45)
- **Visual:** Ask a question whose answer is not in the uploaded PDFs and show `"I couldn't find this information in the uploaded Hyundai brochures."`
- **Narration:**
  "Whenever requested information is absent from the uploaded brochures, the assistant strictly refuses to hallucinate."
