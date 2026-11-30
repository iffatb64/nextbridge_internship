from io import BytesIO
import re
import fitz
from docx2python import docx2python
from fastapi import HTTPException

def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\u00a0", " ")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    cleaned: list[str] = []
    for line in lines:
        if line:
            cleaned.append(line)
        elif cleaned and cleaned[-1] != "":
            cleaned.append("")
    return "\n".join(cleaned).strip()


def extract_pdf_text(file_content: bytes) -> str:
    try:
        with fitz.open(stream=file_content, filetype="pdf") as document:
            pages = [
                page.get_text("text", sort=True)
                for page in document
            ]
        return _clean_text("\n\n".join(pages))
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="The PDF could not be processed.",
        ) from exc





def extract_docx_text(file_content: bytes) -> str:
    """Extract all readable DOCX text using docx2python."""

    try:
        with docx2python(
            BytesIO(file_content),
            duplicate_merged_cells=False,
        ) as document:
            extracted_text = document.text

        return _clean_text(extracted_text)

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="The DOCX file could not be processed.",
        ) from exc


def extract_resume_text(file_content: bytes, extension: str) -> str:
    if extension == ".pdf":
        text = extract_pdf_text(file_content)
    elif extension == ".docx":
        text = extract_docx_text(file_content)
    else:
        raise HTTPException(status_code=415, detail="Unsupported resume format.")

    if len(text.split()) < 5:
        raise HTTPException(
            status_code=422,
            detail=(
                "No meaningful readable text was found. "
                "The document may be scanned, image-based, or corrupted."
            ),
        )
    return text
