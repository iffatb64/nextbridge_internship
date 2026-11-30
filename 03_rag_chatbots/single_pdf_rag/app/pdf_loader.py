from pathlib import Path

from pypdf import PdfReader


PDF_PATH = Path("data/peca_2016.pdf")


def load_pdf_pages(pdf_path: Path) -> list[dict]:
    """
    Extract text page-by-page from a PDF.

    Each page keeps its page number so we can later
    use it as metadata and citations.
    """

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {pdf_path.resolve()}"
        )

    reader = PdfReader(pdf_path)

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text()

        if not text:
            continue

        pages.append(
            {
                "page_number": page_number,
                "text": text
            }
        )

    return pages


def combine_pages(pages: list[dict]) -> str:
    """
    Combine extracted PDF pages into one large string.
    """

    return "\n".join(
        page["text"]
        for page in pages
    )


if __name__ == "__main__":

    pages = load_pdf_pages(PDF_PATH)

    text = combine_pages(pages)

    print(f"Pages extracted: {len(pages)}")
    print(f"Total characters: {len(text):,}")
    print(f"Total words: {len(text.split()):,}")

    print("\nFirst 500 characters:")
    print("-" * 50)
    print(text[:500])