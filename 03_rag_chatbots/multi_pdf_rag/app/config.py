import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


PROJECT_ROOT = Path(__file__).resolve().parent.parent

UPLOAD_DIRECTORY = PROJECT_ROOT / "uploads"
CHROMA_DIRECTORY = PROJECT_ROOT / "chroma_uploads"

UPLOAD_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True,
)

CHROMA_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True,
)

COLLECTION_NAME = "uploaded_pdf_chunks"

MAX_UPLOAD_SIZE_MB = 15
MAX_UPLOAD_SIZE_BYTES = (
    MAX_UPLOAD_SIZE_MB * 1024 * 1024
)

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
TOP_K = 3

# This must later be calibrated using your new embedding model.
SCOPE_THRESHOLD = float(
    os.getenv("SCOPE_THRESHOLD", "0.60")
)
HIGH_CONFIDENCE_THRESHOLD = float(
    os.getenv(
        "HIGH_CONFIDENCE_THRESHOLD",
        "0.72",
    )
)

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

OLLAMA_CHAT_MODEL = os.getenv(
    "OLLAMA_CHAT_MODEL",
    "llama3.2:3b",
)

OLLAMA_EMBEDDING_MODEL = os.getenv(
    "OLLAMA_EMBEDDING_MODEL",
    "embeddinggemma",
)