import re


def clean_page_text(
    text: str,
) -> str:
    """
    Clean PDF text while preserving headings,
    paragraphs and line boundaries.
    """

    cleaned = (
        text.replace("\x00", " ")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )

    cleaned_lines: list[str] = []
    previous_line_was_empty = False

    for raw_line in cleaned.split("\n"):
        line = re.sub(
            r"[ \t]+",
            " ",
            raw_line,
        ).strip()

        if not line:
            if not previous_line_was_empty:
                cleaned_lines.append("")

            previous_line_was_empty = True
            continue

        cleaned_lines.append(line)
        previous_line_was_empty = False

    return "\n".join(
        cleaned_lines
    ).strip()