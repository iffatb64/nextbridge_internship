# Multi-PDF RAG Chatbot (local Ollama models)

Upload up to 10 PDFs (15 MB each), choose them for a conversation and ask questions.
Answers are generated only from the retrieved passages and cite the file name and page.

**Pipeline:** upload validation → page-wise text extraction → 900-character chunks (150 overlap) →
Ollama embeddings → Chroma (metadata: document ID, name, page) → retrieval filtered to the selected documents →
scope guard (score and term overlap) → grounded prompt → Ollama structured answer → citation matching,
orchestrated as a LangGraph workflow and served by FastAPI.

## Setup

```bash
ollama pull llama3.2:3b && ollama pull embeddinggemma
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m scripts.check_ollama  # optional: verify the model connection
uvicorn app.api:app --reload    # open http://127.0.0.1:8000
```

API: `GET /health`, `POST /upload` (multipart field `files`), `POST /ask` with
`{"document_ids": ["..."], "question": "..."}`. Uploaded files and the vector store are created
in `uploads/` and `chroma_uploads/` and are excluded from version control.
