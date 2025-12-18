import os
import magic
import validators
import requests
from django.core.exceptions import ValidationError
from django.conf import settings


def validate_pdf_file(file):
    """Validate PDF file type, size, and content"""

    # Check file size
    max_size = getattr(settings, "MAX_PDF_SIZE", 10 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(
            f"PDF file size must be less than {max_size / (1024 * 1024)}MB"
        )

    # Check file extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext != ".pdf":
        raise ValidationError("Only PDF files are allowed")

    # Check MIME type using python-magic
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)  # Reset file pointer

    if mime != "application/pdf":
        raise ValidationError(
            "Invalid PDF file. File content does not match PDF format."
        )

    return file


def validate_csv_file(file):
    """Validate CSV file type, size, and content"""

    # Check file size
    max_size = getattr(settings, "MAX_CSV_SIZE", 5 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(
            f"CSV file size must be less than {max_size / (1024 * 1024)}MB"
        )

    # Check file extension
    ext = os.path.splitext(file.name)[1].lower()
    if ext != ".csv":
        raise ValidationError("Only CSV files are allowed")

    # Check MIME type
    mime = magic.from_buffer(file.read(2048), mime=True)
    file.seek(0)

    if mime not in ["text/csv", "text/plain", "application/csv"]:
        raise ValidationError(
            "Invalid CSV file. File content does not match CSV format."
        )

    return file


def validate_url(url):
    """Validate URL format and accessibility"""

    # Validate URL format
    if not validators.url(url):
        raise ValidationError("Invalid URL format")

    # Check protocol
    if not url.startswith(("http://", "https://")):
        raise ValidationError("URL must start with http:// or https://")

    # Prevent localhost and private IPs (SSRF protection)
    blocked_domains = ["localhost", "127.0.0.1", "0.0.0.0", "192.168.", "10.", "172."]
    if any(blocked in url.lower() for blocked in blocked_domains):
        raise ValidationError(
            "URLs pointing to local or private networks are not allowed"
        )

    # Check URL accessibility
    try:
        response = requests.head(url, timeout=5, allow_redirects=True)
        if response.status_code >= 400:
            raise ValidationError(
                f"URL is not accessible (Status code: {response.status_code})"
            )
    except requests.exceptions.RequestException as e:
        raise ValidationError(f"Unable to access URL: {str(e)}")

    return url


def sanitize_filename(filename):
    """Sanitize filename to prevent path traversal attacks"""
    import re
    import uuid

    # Get file extension
    name, ext = os.path.splitext(filename)

    # Remove special characters
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[-\s]+", "-", name)

    # Limit length and add UUID for uniqueness
    name = name[:50]
    unique_name = f"{name}_{uuid.uuid4().hex[:8]}{ext}"

    return unique_name
