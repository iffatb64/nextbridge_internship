import re
from collections import Counter

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.cleaner import clean_page_text
from app.pdf_loader import PDF_PATH, load_pdf_pages
from app.schemas import LegalChunk


MAX_CHUNK_SIZE = 3000
CHUNK_OVERLAP = 300

LAW_SOURCE = "The Prevention of Electronic Crimes Act, 2016"

LAW_START_MARKERS = (
    "whereas it is expedient",
    "it is hereby enacted",
    "an act to provide for",
)

# Detect headings such as:
# 1. Short title....—
# 2A. Establishment of the Authority.__
# 24. Cyber stalking.—
# 1[24A. Cyberbullying.—
SECTION_PATTERN = re.compile(
    r"(?m)^[ \t]*"
    r"(?:\d+\s*\[)?"  # Optional amendment marker, such as 1[
    r"(?P<section_number>\d+[A-Z]?)"
    r"\.\s+"
    r"(?P<section_title>[^\n]{1,250}?)"
    r"\s*(?:\.\s*)?"
    r"(?:—|–|_{2,})"
    r"\s*"
)


def remove_table_of_contents(
    pages: list[dict],
) -> list[dict]:
    """
    Remove table-of-contents pages and retain pages
    beginning from the actual statutory text.
    """

    actual_law_pages: list[dict] = []
    law_started = False

    for page in pages:
        cleaned_text = clean_page_text(
            page["text"]
        )

        normalized_text = " ".join(
            cleaned_text.lower().split()
        )

        if not law_started:
            law_started = any(
                marker in normalized_text
                for marker in LAW_START_MARKERS
            )

        if law_started:
            actual_law_pages.append(
                {
                    "page_number": page["page_number"],
                    "text": cleaned_text,
                }
            )

    if not actual_law_pages:
        raise ValueError(
            "Could not detect where the actual law begins."
        )

    return actual_law_pages


def validate_unique_sections(
    section_chunks: list[dict],
) -> None:
    """
    Ensure each legal section number appears only once.

    Duplicate section numbers would create duplicate
    IDs when records are stored in Chroma.
    """

    section_counts = Counter(
        chunk["section_number"]
        for chunk in section_chunks
    )

    duplicate_sections = sorted(
        section_number
        for section_number, count
        in section_counts.items()
        if count > 1
    )

    if duplicate_sections:
        raise ValueError(
            "Duplicate legal sections detected: "
            f"{duplicate_sections}"
        )


def validate_key_sections(
    section_chunks: list[dict],
) -> None:
    """
    Confirm that important PECA sections were detected
    as separate sections.
    """

    detected_sections = {
        chunk["section_number"]
        for chunk in section_chunks
    }

    required_sections = {
        "1",
        "2",
        "2A",
        "3",
        "24",
        "24A",
    }

    missing_sections = sorted(
        required_sections - detected_sections
    )

    if missing_sections:
        raise ValueError(
            "Important PECA sections were not detected: "
            f"{missing_sections}"
        )


def split_into_sections(
    pages: list[dict],
) -> list[dict]:
    """
    Split the statutory text along legal section headings.

    Examples:
        1. Short title...
        2. Definitions...
        2A. Establishment of the Authority...
        24. Cyber stalking...
        1[24A. Cyberbullying...
    """

    full_text = "\n".join(
        page["text"]
        for page in pages
    )

    matches = list(
        SECTION_PATTERN.finditer(full_text)
    )

    if not matches:
        raise ValueError(
            "No legal sections were detected."
        )

    section_chunks: list[dict] = []

    for index, match in enumerate(matches):
        section_start = match.start()

        if index + 1 < len(matches):
            section_end = matches[
                index + 1
            ].start()
        else:
            section_end = len(full_text)

        section_text = full_text[
            section_start:section_end
        ].strip()

        # Convert:
        # 1[24A. Cyberbullying...
        #
        # into:
        # 24A. Cyberbullying...
        section_text = re.sub(
            r"^\s*\d+\s*\[",
            "",
            section_text,
            count=1,
        )

        section_number = match.group(
            "section_number"
        )

        section_title = " ".join(
            match.group(
                "section_title"
            ).split()
        )

        section_chunks.append(
            {
                "chunk_id": (
                    f"peca_section_{section_number}"
                ),
                "section_number": section_number,
                "section_title": section_title,
                "text": section_text,
                "source": LAW_SOURCE,
            }
        )

    validate_unique_sections(
        section_chunks
    )

    validate_key_sections(
        section_chunks
    )

    return section_chunks


def split_oversized_sections(
    section_chunks: list[dict],
) -> list[LegalChunk]:
    """
    Keep smaller legal sections intact.

    Sections exceeding MAX_CHUNK_SIZE are divided into
    smaller overlapping retrieval chunks.
    """

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=MAX_CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        separators=[
            "\n\n",
            "\n(",
            "\n",
            ". ",
            " ",
            "",
        ],
    )

    final_chunks: list[LegalChunk] = []

    for section in section_chunks:
        section_text = section["text"]

        # Preserve the entire section when it is small enough.
        if len(section_text) <= MAX_CHUNK_SIZE:
            final_chunks.append(
                LegalChunk(
                    chunk_id=section["chunk_id"],
                    section_number=section[
                        "section_number"
                    ],
                    section_title=section[
                        "section_title"
                    ],
                    text=section_text,
                    source=section["source"],
                    part_number=1,
                    character_count=len(
                        section_text
                    ),
                )
            )

            continue

        # Divide only unusually large sections.
        section_parts = text_splitter.split_text(
            section_text
        )

        for part_number, part_text in enumerate(
            section_parts,
            start=1,
        ):
            final_chunks.append(
                LegalChunk(
                    chunk_id=(
                        f"{section['chunk_id']}"
                        f"_part_{part_number}"
                    ),
                    section_number=section[
                        "section_number"
                    ],
                    section_title=section[
                        "section_title"
                    ],
                    text=part_text,
                    source=section["source"],
                    part_number=part_number,
                    character_count=len(
                        part_text
                    ),
                )
            )

    if not final_chunks:
        raise ValueError(
            "No final retrieval chunks were created."
        )

    # Final protection before sending IDs to Chroma.
    final_chunk_ids = [
        chunk.chunk_id
        for chunk in final_chunks
    ]

    id_counts = Counter(
        final_chunk_ids
    )

    duplicate_ids = sorted(
        chunk_id
        for chunk_id, count in id_counts.items()
        if count > 1
    )

    if duplicate_ids:
        raise ValueError(
            "Duplicate final chunk IDs detected: "
            f"{duplicate_ids}"
        )

    return final_chunks


def build_section_chunks() -> tuple[
    list[dict],
    list[dict],
]:
    """
    Load, clean and split the PDF into original
    section-level chunks.

    Returns:
        A tuple containing:
        - cleaned law pages
        - section-level chunks
    """

    extracted_pages = load_pdf_pages(
        PDF_PATH
    )

    law_pages = remove_table_of_contents(
        extracted_pages
    )

    section_chunks = split_into_sections(
        law_pages
    )

    return law_pages, section_chunks


def build_legal_chunks() -> list[LegalChunk]:
    """
    Run the complete preprocessing pipeline and return
    validated chunks ready for embedding and Chroma.
    """

    _, section_chunks = build_section_chunks()

    return split_oversized_sections(
        section_chunks
    )


def main() -> None:
    law_pages, section_chunks = (
        build_section_chunks()
    )

    final_chunks = split_oversized_sections(
        section_chunks
    )

    largest_chunk = max(
        final_chunks,
        key=lambda chunk: chunk.character_count,
    )

    smallest_chunk = min(
        final_chunks,
        key=lambda chunk: chunk.character_count,
    )

    print(
        f"Pages after TOC removal: "
        f"{len(law_pages)}"
    )

    print(
        f"Original legal sections: "
        f"{len(section_chunks)}"
    )

    print(
        f"Final retrieval chunks: "
        f"{len(final_chunks)}"
    )

    print(
        "No duplicate section numbers "
        "or chunk IDs detected."
    )

    print(
        f"Largest chunk: "
        f"{largest_chunk.character_count} characters"
    )

    print(
        f"Smallest chunk: "
        f"{smallest_chunk.character_count} characters"
    )

    print("\nFIRST THREE FINAL CHUNKS")
    print("=" * 70)

    for chunk in final_chunks[:3]:
        print(
            f"\nChunk ID: {chunk.chunk_id}"
        )
        print(
            f"Section: {chunk.section_number}"
        )
        print(
            f"Title: {chunk.section_title}"
        )
        print(
            f"Part: {chunk.part_number}"
        )
        print(
            f"Characters: "
            f"{chunk.character_count}"
        )
        print(
            f"Text:\n{chunk.text[:500]}"
        )
        print("-" * 70)


if __name__ == "__main__":
    main()