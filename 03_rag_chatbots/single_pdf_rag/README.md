# Single-PDF RAG Chatbot (Prevention of Electronic Crimes Act, 2016)

Answers questions only from one PDF, cites the legal section it used, and declines unrelated questions.

**Pipeline:** PDF loader → cleaner (table of contents removed) → section-based chunker → Gemini embeddings →
Chroma vector store → top-3 retrieval → scope guard (score ≥ 0.65) → grounded prompt → Gemini structured answer →
citation check, orchestrated as a LangGraph workflow and served by FastAPI.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add your GEMINI_API_KEY
python -m app.vector_store      # builds chroma_db/ from data/peca_2016.pdf (run once)
uvicorn app.api:app --reload    # open http://127.0.0.1:8000
```

## Useful commands

```bash
python -m app.chunker           # chunking statistics
python -m app.scope_evaluation  # retrieval scores for the scope-threshold calibration questions
python scripts/inspect_pdf_pages.py
```

API: `GET /health`, `POST /ask` with `{"question": "..."}`.
