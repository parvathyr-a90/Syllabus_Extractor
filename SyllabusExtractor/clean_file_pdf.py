import re
from collections import Counter


def clean_pdf_text(text: str) -> str:
    """Normalize extracted PDF text."""

    if not text:
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove unnecessary spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def clean_pdf_pages(pages: list[str]) -> list[dict]:
    """
    Clean PDF pages and remove empty pages.

    Returns:
        List containing original page number and cleaned text.
    """

    cleaned_pages = []

    # Step 1: Clean each page
    for page_number, page in enumerate(pages, start=1):

        cleaned_text = clean_pdf_text(page)

        cleaned_pages.append({
            "page_number": page_number,
            "text": cleaned_text
        })

    # Step 2: Identify repeated headers and footers
    headers = []
    footers = []

    for page in cleaned_pages:
        lines = [
            line.strip()
            for line in page["text"].splitlines()
            if line.strip()
        ]

        if lines:
            headers.append(lines[0])
            footers.append(lines[-1])

    header_counts = Counter(headers)
    footer_counts = Counter(footers)

    threshold = max(3, int(len(pages) * 0.7))

    repeated_headers = {
        text
        for text, count in header_counts.items()
        if count >= threshold
    }

    repeated_footers = {
        text
        for text, count in footer_counts.items()
        if count >= threshold
    }

    # Step 3: Remove repeated headers and footers
    final_pages = []

    for page in cleaned_pages:

        lines = [
            line for line in page["text"].splitlines()
            if line.strip()
        ]

        if lines and lines[0].strip() in repeated_headers:
            lines.pop(0)

        if lines and lines[-1].strip() in repeated_footers:
            lines.pop()

        cleaned_text = "\n".join(lines).strip()

        # Step 4: Remove empty pages
        if not cleaned_text:
            continue

        final_pages.append({
            "page_number": page["page_number"],
            "text": cleaned_text
        })

    return final_pages