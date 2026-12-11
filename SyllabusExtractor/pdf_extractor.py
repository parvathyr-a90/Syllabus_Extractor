import logging
from pathlib import Path

import pymupdf

# Configure logger
logger = logging.getLogger(__name__)

# Configuration
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_PAGES = 100


# Custom Exceptions
class PDFExtractionError(Exception):
    """Raised when PDF extraction fails."""
    pass


class PDFValidationError(PDFExtractionError):
    """Raised when PDF validation fails."""
    pass


# Validate PDF Document
def validate_document(document: pymupdf.Document) -> None:
    """
    Validate PDF before extracting text.
    """

    if not document.is_pdf:
        raise PDFValidationError(
            "The uploaded document is not a valid PDF."
        )

    if document.needs_pass:
        raise PDFValidationError(
            "Password-protected PDFs are not supported."
        )

    if document.page_count == 0:
        raise PDFValidationError(
            "The PDF contains no pages."
        )

    if document.page_count > MAX_PAGES:
        raise PDFValidationError(
            f"PDF exceeds the maximum limit of {MAX_PAGES} pages."
        )


# Common PDF Extraction Logic
def extract_pages(document: pymupdf.Document) -> list[str]:
    """
    Extract text from each page.

    Returns:
        List of strings, one string per page.
    """

    validate_document(document)

    pages = []

    for page_number, page in enumerate(document, start=1):

        try:
            text = page.get_text("text", sort=True)

            pages.append(text)

        except Exception as exc:

            logger.exception(
                "Failed to extract text from page %s",
                page_number
            )

            raise PDFExtractionError(
                f"Failed to extract page {page_number}."
            ) from exc

    return pages




# OPTION B: Extract PDF from Bytes
def extract_pdf_from_bytes(
    pdf_bytes: bytes
) -> list[str]:
    """
    Extract text from PDF bytes.

    Useful for FastAPI uploaded files.

    Args:
        pdf_bytes: PDF file content as bytes.

    Returns:
        List containing text from each page.
    """

    # Check empty file
    if not pdf_bytes:
        raise PDFValidationError(
            "PDF content is empty."
        )

    # Check file size
    if len(pdf_bytes) > MAX_FILE_SIZE:
        raise PDFValidationError(
            "PDF exceeds the maximum allowed file size."
        )

    # Validate PDF header
    if not pdf_bytes[:1024].lstrip().startswith(b"%PDF-"):
        raise PDFValidationError(
            "Invalid PDF file header."
        )

    try:
        # Open PDF directly from memory
        with pymupdf.open(
            stream=pdf_bytes,
            filetype="pdf"
        ) as document:

            return extract_pages(document)

    except PDFExtractionError as exc:

        logger.exception(
            "Failed to extract PDF from bytes."
        )

        raise PDFExtractionError(
            "Unable to read uploaded PDF."
        ) from exc


