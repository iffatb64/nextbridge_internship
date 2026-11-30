from pathlib import Path

from pypdf import PdfReader


def load_pdf_pages(
    pdf_path: Path,
) -> list[dict]:
    """
    Extract text page-by-page from an uploaded PDF.
    """

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {pdf_path}"
        )

    reader = PdfReader(
        str(pdf_path)
    )

    pages: list[dict] = []
    total_characters = 0

    for page_index, page in enumerate(
        reader.pages,
        start=1,
    ):
        text = page.extract_text() or ""
        total_characters += len(text.strip())

        pages.append(
            {
                "page_number": page_index,
                "text": text,
            }
        )

    if not pages:
        raise ValueError(
            "The uploaded PDF contains no pages."
        )

    if total_characters < 50:
        raise ValueError(
            "No readable text was extracted. "
            "The PDF may be scanned or image-based."
        )

    return pages