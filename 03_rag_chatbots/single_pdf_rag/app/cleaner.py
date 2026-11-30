import re


def clean_page_text(text: str) -> str:
    """
    Remove PDF formatting noise while preserving legal text.
    """

    # Remove page labels such as "Page 1 of 39"
    text = re.sub(
        r"Page\s+\d+\s+of\s+\d+",
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Normalize legal-heading artifacts:
    # ".__", ".___", ".—" and ".–" become ".—"
    text = re.sub(
        r"\.\s*(?:_{2,}|—|–)\s*",
        ".— ",
        text,
    )

    # Remove spaces before line breaks
    text = re.sub(
        r"[ \t]+\n",
        "\n",
        text,
    )

    # Reduce excessive blank lines
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()