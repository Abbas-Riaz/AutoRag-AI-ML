from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
from chatbot.models import UploadedDocument, ScrapedURL
from chatbot.validators import validate_pdf_file, validate_csv_file, validate_url
import io

class Issue5APITestCase(TestCase):

    def setUp(self):
        # Create user
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="TestPass123")
        self.client = APIClient()
        # Authenticate user
        response = self.client.post("/login/", {"username": "testuser", "password": "TestPass123"}, format='json')
        self.token = response.data.get('access') if response.status_code == 200 else None
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    # ------------------------------
    # File Upload Tests
    # ------------------------------
    def test_upload_pdf_success(self):
        file_content = b"%PDF-1.4 Test PDF content"
        pdf_file = SimpleUploadedFile("test.pdf", file_content, content_type="application/pdf")
        response = self.client.post("/chatbot/upload/pdf/", {'file': pdf_file, 'file_type': 'pdf'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(UploadedDocument.objects.count(), 1)
        self.assertEqual(UploadedDocument.objects.first().file_type, 'pdf')

    def test_upload_csv_success(self):
        csv_content = b"name,age\nJohn,30\nJane,25"
        csv_file = SimpleUploadedFile("test.csv", csv_content, content_type="text/csv")
        response = self.client.post("/chatbot/upload/csv/", {'file': csv_file, 'file_type': 'csv'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(UploadedDocument.objects.count(), 1)
        self.assertEqual(UploadedDocument.objects.first().file_type, 'csv')

    def test_upload_invalid_file_type(self):
        txt_file = SimpleUploadedFile("test.txt", b"some text", content_type="text/plain")
        response = self.client.post("/chatbot/upload/pdf/", {'file': txt_file, 'file_type': 'pdf'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ------------------------------
    # URL Tests
    # ------------------------------
    def test_add_valid_url(self):
        url_data = {"url": "https://example.com"}
        response = self.client.post("/chatbot/add-url/", url_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(ScrapedURL.objects.count(), 1)
        self.assertEqual(ScrapedURL.objects.first().url, "https://example.com")

    def test_add_invalid_url(self):
        url_data = {"url": "ftp://localhost"}
        response = self.client.post("/chatbot/add-url/", url_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ------------------------------
    # List Uploads Tests
    # ------------------------------
    def test_list_uploads(self):
        # Create a document and URL
        doc = UploadedDocument.objects.create(user=self.user, file_name="test.pdf", file_type="pdf", file_size=1024, file="uploads/test.pdf")
        url = ScrapedURL.objects.create(user=self.user, url="https://example.com")
        response = self.client.get("/chatbot/uploads/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('documents', response.data['data']['uploads'])
        self.assertIn('urls', response.data['data']['uploads'])
        self.assertEqual(len(response.data['data']['uploads']['documents']), 1)
        self.assertEqual(len(response.data['data']['uploads']['urls']), 1)

    # ------------------------------
    # Delete Uploads Tests
    # ------------------------------
    def test_delete_document(self):
        doc = UploadedDocument.objects.create(user=self.user, file_name="test.pdf", file_type="pdf", file_size=1024, file="uploads/test.pdf")
        response = self.client.delete(f"/chatbot/delete/document/{doc.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(UploadedDocument.objects.count(), 0)

    def test_delete_url(self):
        url = ScrapedURL.objects.create(user=self.user, url="https://example.com")
        response = self.client.delete(f"/chatbot/delete/url/{url.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ScrapedURL.objects.count(), 0)

    # ------------------------------
    # Validator Tests
    # ------------------------------
    def test_validate_pdf_file_success(self):
        file_content = b"%PDF-1.4 test"
        pdf_file = SimpleUploadedFile("file.pdf", file_content, content_type="application/pdf")
        validated_file = validate_pdf_file(pdf_file)
        self.assertEqual(validated_file, pdf_file)

    def test_validate_csv_file_success(self):
        csv_file = SimpleUploadedFile("file.csv", b"name,age\nJohn,30", content_type="text/csv")
        validated_file = validate_csv_file(csv_file)
        self.assertEqual(validated_file, csv_file)

    def test_validate_url_success(self):
        url = "https://example.com"
        validated_url = validate_url(url)
        self.assertEqual(validated_url, url)
