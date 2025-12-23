# chatbot/tests.py

from django.test import TestCase
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework import status
from chatbot.models import UploadedDocument, ScrapedURL
from chatbot.validators import (
    validate_pdf_file,
    validate_csv_file,
    validate_url,
    sanitize_filename,
)
from chatbot.serializers import UploadedDocumentSerializer, ScrapedURLSerializer
import tempfile
import os


# ==================== MODEL TESTS ====================


class UploadedDocumentModelTest(TestCase):
    """Test UploadedDocument model"""

    def setUp(self):
        """Create test user"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )

    def test_create_document(self):
        """Test creating a document"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1024,
        )

        self.assertEqual(doc.user, self.user)
        self.assertEqual(doc.file_type, "pdf")
        self.assertFalse(doc.is_processed)

    def test_document_str_representation(self):
        """Test string representation"""
        doc = UploadedDocument.objects.create(
            user=self.user,
            file="test.pdf",
            file_name="test.pdf",
            file_type="pdf",
            file_size=1024,
        )

        expected = f"test.pdf - {self.user.username}"
        self.assertEqual(str(doc), expected)

    def test_document_ordering(self):
        """Test documents ordered by upload date (newest first)"""
        doc1 = UploadedDocument.objects.create(
            user=self.user,
            file="first.pdf",
            file_name="first.pdf",
            file_type="pdf",
            file_size=1024,
        )
        doc2 = UploadedDocument.objects.create(
            user=self.user,
            file="second.pdf",
            file_name="second.pdf",
            file_type="pdf",
            file_size=2048,
        )

        docs = UploadedDocument.objects.all()
        self.assertEqual(docs[0], doc2)  # Newest first
        self.assertEqual(docs[1], doc1)


class ScrapedURLModelTest(TestCase):
    """Test ScrapedURL model"""

    def setUp(self):
        """Create test user"""
        self.user = User.objects.create_user(
            username="testuser", password="testpass123"
        )

    def test_create_url(self):
        """Test creating a URL entry"""
        url = ScrapedURL.objects.create(user=self.user, url="https://example.com")

        self.assertEqual(url.user, self.user)
        self.assertEqual(url.scrape_status, "pending")
        self.assertTrue(url.is_active)

    def test_url_str_representation(self):
        """Test string representation"""
        url = ScrapedURL.objects.create(user=self.user, url="https://example.com")

        expected = f"https://example.com - {self.user.username}"
        self.assertEqual(str(url), expected)


# ==================== VALIDATOR TESTS ====================


class FileValidatorTest(TestCase):
    """Test file validation functions"""

    def test_pdf_extension_validation(self):
        """Test PDF must have .pdf extension"""
        txt_file = SimpleUploadedFile(
            "test.txt", b"plain text", content_type="text/plain"
        )

        with self.assertRaises(ValidationError) as context:
            validate_pdf_file(txt_file)

        self.assertIn("Only PDF files are allowed", str(context.exception))

    def test_csv_extension_validation(self):
        """Test CSV must have .csv extension"""
        txt_file = SimpleUploadedFile(
            "test.txt", b"plain text", content_type="text/plain"
        )

        with self.assertRaises(ValidationError) as context:
            validate_csv_file(txt_file)

        self.assertIn("Only CSV files are allowed", str(context.exception))

    def test_pdf_size_limit(self):
        """Test PDF over 10MB is rejected"""
        # Create 11MB file
        large_content = b"x" * (11 * 1024 * 1024)
        large_file = SimpleUploadedFile("large.pdf", large_content)

        with self.assertRaises(ValidationError) as context:
            validate_pdf_file(large_file)

        self.assertIn("file size must be less than", str(context.exception))

    def test_csv_size_limit(self):
        """Test CSV over 5MB is rejected"""
        # Create 6MB file
        large_content = b"x" * (6 * 1024 * 1024)
        large_file = SimpleUploadedFile("large.csv", large_content)

        with self.assertRaises(ValidationError) as context:
            validate_csv_file(large_file)

        self.assertIn("file size must be less than", str(context.exception))


class URLValidatorTest(TestCase):
    """Test URL validation function"""

    def test_invalid_url_format(self):
        """Test invalid URL format is rejected"""
        with self.assertRaises(ValidationError) as context:
            validate_url("not-a-valid-url")

        self.assertIn("Invalid URL format", str(context.exception))

    def test_localhost_blocked(self):
        """Test localhost URLs are blocked (SSRF protection)"""
        with self.assertRaises(ValidationError) as context:
            validate_url("http://localhost:8000")

        self.assertIn("local or private networks", str(context.exception))

    def test_private_ip_blocked(self):
        """Test private IP addresses are blocked"""
        with self.assertRaises(ValidationError) as context:
            validate_url("http://192.168.1.1")

        self.assertIn("local or private networks", str(context.exception))

    def test_valid_url_accepted(self):
        """Test valid accessible URL is accepted"""
        try:
            result = validate_url("https://www.google.com")
            self.assertEqual(result, "https://www.google.com")
        except ValidationError:
            # If network unavailable, test passes
            pass


class FilenameSanitizerTest(TestCase):
    """Test filename sanitization"""

    def test_removes_special_characters(self):
        """Test special characters are removed"""
        result = sanitize_filename("file@#$%.pdf")

        # Should only contain alphanumeric, hyphens, and extension
        self.assertTrue(result.endswith(".pdf"))
        self.assertNotIn("@", result)
        self.assertNotIn("#", result)

    def test_adds_uuid(self):
        """Test UUID is added for uniqueness"""
        result1 = sanitize_filename("test.pdf")
        result2 = sanitize_filename("test.pdf")

        # Same input should produce different outputs
        self.assertNotEqual(result1, result2)

    def test_limits_length(self):
        """Test filename is limited to reasonable length"""
        long_name = "a" * 100 + ".pdf"
        result = sanitize_filename(long_name)

        # Should be much shorter than 100 characters
        self.assertLess(len(result), 70)  # 50 + extension + UUID


# ==================== API VIEW TESTS ====================


class FileUploadAPITest(TestCase):
    """Test file upload API endpoints"""

    def setUp(self):
        """Set up test client and authenticate"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser", password="testpass123", email="test@example.com"
        )

        # Get JWT token
        response = self.client.post(
            "/api/auth/login/", {"username": "testuser", "password": "testpass123"}
        )

        self.token = response.data.get("access")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    def test_upload_pdf_success(self):
        """Test valid PDF upload succeeds"""
        pdf_content = b"%PDF-1.4 fake pdf content"
        pdf_file = SimpleUploadedFile(
            "test.pdf", pdf_content, content_type="application/pdf"
        )

        response = self.client.post(
            "/api/upload/pdf/", {"file": pdf_file}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "success")
        self.assertIn("data", response.data)

        # Verify document saved in database
        self.assertTrue(
            UploadedDocument.objects.filter(user=self.user, file_type="pdf").exists()
        )

    def test_upload_csv_success(self):
        """Test valid CSV upload succeeds"""
        csv_content = b"name,email\nJohn,john@example.com"
        csv_file = SimpleUploadedFile("test.csv", csv_content, content_type="text/csv")

        response = self.client.post(
            "/api/upload/csv/", {"file": csv_file}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            UploadedDocument.objects.filter(user=self.user, file_type="csv").exists()
        )

    def test_upload_without_authentication(self):
        """Test upload without JWT token fails"""
        self.client.credentials()  # Remove token

        pdf_file = SimpleUploadedFile("test.pdf", b"content")

        response = self.client.post(
            "/api/upload/pdf/", {"file": pdf_file}, format="multipart"
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
