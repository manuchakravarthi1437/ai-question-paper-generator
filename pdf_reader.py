"""PDF syllabus extraction and validation utilities using PyPDF."""

from dataclasses import dataclass
import io
import re
from typing import BinaryIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB upload limit
MAX_PDF_PAGES = 50
MAX_EXTRACTED_CHARS = 25_000


class PDFExtractionError(Exception):
    """User-friendly error raised when an uploaded PDF cannot be processed."""


@dataclass
class PDFExtractionResult:
    """Structured result returned after reading a syllabus PDF."""

    filename: str
    text: str
    total_pages: int
    pages_processed: int
    char_count: int
    was_truncated: bool


def _clean_extracted_text(raw_text: str) -> str:
    """Normalize whitespace and strip control characters from extracted PDF text."""
    # Remove null bytes and normalize line endings
    cleaned = raw_text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    # Collapse excessive spaces/tabs on each line while keeping paragraph breaks
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_text_from_pdf(
    uploaded_file: BinaryIO,
    filename: str = "syllabus.pdf",
) -> PDFExtractionResult:
    """Validate and extract readable text from an in-memory syllabus PDF.

    Args:
        uploaded_file: File-like binary stream (e.g., Streamlit UploadedFile).
        filename: Original name of the uploaded file for validation/display.

    Returns:
        PDFExtractionResult containing cleaned text and extraction metadata.

    Raises:
        PDFExtractionError: If the file is missing, oversized, invalid, encrypted,
            corrupted, or contains no extractable text.
    """
    if uploaded_file is None:
        raise PDFExtractionError("Please upload a PDF file before generating questions.")

    if not filename.lower().endswith(".pdf"):
        raise PDFExtractionError("Invalid file type. Please upload a valid .pdf file.")

    try:
        uploaded_file.seek(0)
        file_bytes = uploaded_file.read()
    except Exception as exc:
        raise PDFExtractionError("Could not read the uploaded file. Please try uploading it again.") from exc

    if not file_bytes:
        raise PDFExtractionError("The uploaded PDF file is empty. Please upload a non-empty syllabus PDF.")

    if len(file_bytes) > MAX_PDF_SIZE_BYTES:
        max_mb = MAX_PDF_SIZE_BYTES // (1024 * 1024)
        raise PDFExtractionError(
            f"The uploaded PDF exceeds the {max_mb} MB size limit. Please upload a smaller file."
        )

    if not file_bytes.lstrip().startswith(b"%PDF"):
        raise PDFExtractionError("The uploaded file does not appear to be a valid PDF document.")

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise PDFExtractionError(
            "The uploaded PDF appears to be corrupted or unreadable. Please try a different file."
        ) from exc
    except Exception as exc:
        raise PDFExtractionError("Unable to open the PDF file. Please ensure it is a standard PDF.") from exc

    if reader.is_encrypted:
        try:
            # Attempt empty-password decryption for owner-restricted PDFs
            decrypt_status = reader.decrypt("")
            if decrypt_status == 0:
                raise PDFExtractionError(
                    "This PDF is password-protected. Please upload an unlocked syllabus PDF."
                )
        except PDFExtractionError:
            raise
        except Exception as exc:
            raise PDFExtractionError(
                "This PDF is encrypted and cannot be read. Please upload an unlocked PDF."
            ) from exc

    total_pages = len(reader.pages)
    if total_pages == 0:
        raise PDFExtractionError("The uploaded PDF contains no pages.")

    pages_to_read = min(total_pages, MAX_PDF_PAGES)
    was_truncated = total_pages > MAX_PDF_PAGES

    extracted_chunks: list[str] = []
    current_length = 0

    for page_index in range(pages_to_read):
        try:
            page_text = reader.pages[page_index].extract_text() or ""
        except Exception:
            # Skip individual malformed page streams if other pages remain readable
            page_text = ""

        cleaned_page = _clean_extracted_text(page_text)
        if not cleaned_page:
            continue

        remaining = MAX_EXTRACTED_CHARS - current_length
        if remaining <= 0:
            was_truncated = True
            break

        if len(cleaned_page) > remaining:
            extracted_chunks.append(cleaned_page[:remaining].rstrip())
            current_length += remaining
            was_truncated = True
            break

        extracted_chunks.append(cleaned_page)
        current_length += len(cleaned_page)

    full_text = "\n\n".join(extracted_chunks).strip()
    if not full_text:
        raise PDFExtractionError(
            "No readable text was found in this PDF. It may be a scanned or image-only PDF. "
            "Please upload a text-based PDF or use Manual Input."
        )

    return PDFExtractionResult(
        filename=filename,
        text=full_text,
        total_pages=total_pages,
        pages_processed=pages_to_read,
        char_count=len(full_text),
        was_truncated=was_truncated,
    )
