# table of contents repeats section names without containing the actual law. A search for:
#  for example: What are the powers of the Authority?
# might retrieve: from the table of conetent page instead of the 
# from the contents page instead of the actual Section 2B text.
# So we clean and inspect first.

# We need to identify:
#     table of Contents pages = exclude from vector DB
#     Actual law pages = include
# This is called document preprocessing.

from pathlib import Path

from pypdf import PdfReader


PDF_PATH = Path("data/peca_2016.pdf")


def inspect_pages(pdf_path: Path) -> None:
    reader = PdfReader(pdf_path)

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        # Replace newlines with spaces just for readable preview
        preview = " ".join(text.split())

        print("=" * 80)
        print(f"PDF PAGE {page_number}")
        print("=" * 80)

        # Only show first 250 characters
        print(preview[:250])
        print()


if __name__ == "__main__":
    inspect_pages(PDF_PATH)