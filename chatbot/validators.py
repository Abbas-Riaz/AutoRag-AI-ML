import os
import magic
import validators
import requests
from django.core.exceptions import ValidationError
from django.conf import settings


def validate_pdf_file(file):
    """Validate PDF file type, size, and content"""

    # Enforce maximum allowed PDF size (default: 10MB)
    max_size = getattr(settings, "MAX_PDF_SIZE", 10 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(
            f"PDF file size must be less than {max_size / (1024 * 1024)}MB"
        )

    # Prevent fake PDFs by checking file extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext != ".pdf":
        raise ValidationError("Only PDF files are allowed")

    # Verify actual file content using magic (security against renamed files)
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)  # Reset pointer so Django can read file later

    # Ensure file content truly matches PDF format
    if mime != "application/pdf":
        raise ValidationError(
            "Invalid PDF file. File content does not match PDF format."
        )

    return file


def validate_csv_file(file):
    """Validate CSV file type, size, and content"""

    # Enforce maximum allowed CSV size (default: 5MB)
    max_size = getattr(settings, "MAX_CSV_SIZE", 5 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(
            f"CSV file size must be less than {max_size / (1024 * 1024)}MB"
        )

    # Block non-CSV extensions early
    ext = os.path.splitext(file.name)[1].lower()
    if ext != ".csv":
        raise ValidationError("Only CSV files are allowed")

    # Validate actual MIME type to avoid disguised files
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)  # Reset pointer for later processing

    # Accept common CSV MIME types across platforms
    if mime not in ["text/csv", "text/plain", "application/csv"]:
        raise ValidationError(
            "Invalid CSV file. File content does not match CSV format."
        )

    return file


def validate_url(url):
    """Validate URL format and accessibility"""

    # Validate URL syntax (scheme, domain, structure)
    if not validators.url(url):
        raise ValidationError("Invalid URL format")

    # Explicitly allow only HTTP/HTTPS protocols
    if not url.startswith(("http://", "https://")):
        raise ValidationError("URL must start with http:// or https://")

    # Prevent SSRF attacks by blocking localhost & private networks
    blocked_domains = ["localhost", "127.0.0.1", "0.0.0.0", "192.168.", "10.", "172."]
    if any(blocked in url.lower() for blocked in blocked_domains):
        raise ValidationError(
            "URLs pointing to local or private networks are not allowed"
        )

    # Perform lightweight HEAD request to verify accessibility
    try:
        response = requests.head(url, timeout=5, allow_redirects=True)
        if response.status_code >= 400:
            raise ValidationError(
                f"URL is not accessible (Status code: {response.status_code})"
            )
    except requests.exceptions.RequestException as e:
        # Handle network failures, timeouts, DNS issues
        raise ValidationError(f"Unable to access URL: {str(e)}")

    return url


def sanitize_filename(filename):
    """Sanitize filename to prevent path traversal attacks"""
    import re
    import uuid

    # Split filename and extension safely
    name, ext = os.path.splitext(filename)

    # Remove special characters to avoid filesystem issues
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[-\s]+", "-", name)

    # Limit filename length and add UUID to prevent collisions
    name = name[:50]
    unique_name = f"{name}_{uuid.uuid4().hex[:8]}{ext}"

    return unique_name
