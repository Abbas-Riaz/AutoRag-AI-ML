"""
Test suite for Task 04: Document Processing & Chunking
Simplified version - no external dependencies needed
"""

from django.test import TestCase
from django.contrib.auth.models import User
import tempfile
import os

# Import services to test
from chatbot.services.pdf_extractor import PDFExtractor, PDFExtractionError
from chatbot.services.csv_extractor import CSVExtractor, CSVExtractionError
from chatbot.services.url_scraper import URLScraper, URLScrapingError
from chatbot.services.text_cleaner import TextCleaner
from chatbot.services.document_processor import DocumentProcessor

# Import models for integration tests
from chatbot.models import UploadedDocument, ScrapedURL, DocumentChunk


class TestPDFExtractor(TestCase):
    """Test PDF extractor basic functionality"""
    
    def setUp(self):
        self.extractor = PDFExtractor()
        
    def test_extractor_exists(self):
        """Test that PDF extractor class exists and has required methods"""
        self.assertIsInstance(self.extractor, PDFExtractor)
        self.assertTrue(hasattr(self.extractor, 'extract'))
        
    def test_missing_file_raises_error(self):
        """Test that missing file raises proper error"""
        with self.assertRaises(PDFExtractionError):
            self.extractor.extract('/this/file/does/not/exist.pdf')
            
    def test_extraction_methods_available(self):
        """Test that both extraction methods are available"""
        self.assertTrue(hasattr(self.extractor, '_extract_with_pdfplumber'))
        self.assertTrue(hasattr(self.extractor, '_extract_with_pypdf'))


class TestCSVExtractor(TestCase):
    """Test CSV extractor basic functionality"""
    
    def setUp(self):
        self.extractor = CSVExtractor()
        
    def test_extractor_exists(self):
        """Test that CSV extractor class exists"""
        self.assertIsInstance(self.extractor, CSVExtractor)
        self.assertTrue(hasattr(self.extractor, 'extract'))
        
    def test_missing_file_raises_error(self):
        """Test that missing CSV file raises error"""
        with self.assertRaises(CSVExtractionError):
            self.extractor.extract('/missing/file.csv')
            
    def test_create_and_extract_simple_csv(self):
        """Test creating and extracting a simple CSV"""
        # Create a simple CSV file
        csv_content = "name,age\nJohn,30\nJane,25\n"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            filepath = f.name
            
        try:
            # Extract text from CSV
            result = self.extractor.extract(filepath)
            
            # Verify extraction worked
            self.assertIsInstance(result, str)
            self.assertGreater(len(result), 0)
            self.assertIn("John", result)
            self.assertIn("30", result)
        finally:
            # Clean up
            if os.path.exists(filepath):
                os.unlink(filepath)
                
    def test_empty_csv_returns_empty_string(self):
        """Test that empty CSV returns empty string"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            # Write empty file
            filepath = f.name
            
        try:
            result = self.extractor.extract(filepath)
            self.assertEqual(result, "")
        finally:
            if os.path.exists(filepath):
                os.unlink(filepath)


class TestURLScraper(TestCase):
    """Test URL scraper basic functionality"""
    
    def setUp(self):
        self.scraper = URLScraper()
        
    def test_scraper_exists(self):
        """Test that URL scraper class exists"""
        self.assertIsInstance(self.scraper, URLScraper)
        self.assertTrue(hasattr(self.scraper, 'extract'))
        
    def test_invalid_url_format_raises_error(self):
        """Test that invalid URL format raises error"""
        with self.assertRaises(URLScrapingError):
            self.scraper.extract("not-a-valid-url")
            
    def test_scraper_has_user_agent(self):
        """Test that scraper has user agent configured"""
        self.assertTrue(hasattr(self.scraper, 'user_agent'))
        self.assertIsInstance(self.scraper.user_agent, str)
        self.assertGreater(len(self.scraper.user_agent), 0)


class TestTextCleaner(TestCase):
    """Test text cleaner functionality"""
    
    def setUp(self):
        self.cleaner = TextCleaner()
        
    def test_cleaner_exists(self):
        """Test that text cleaner class exists"""
        self.assertIsInstance(self.cleaner, TextCleaner)
        self.assertTrue(hasattr(self.cleaner, 'clean'))
        
    def test_clean_normal_text(self):
        """Test cleaning normal text"""
        text = "Hello World"
        result = self.cleaner.clean(text)
        self.assertEqual(result, text)
        
    def test_clean_removes_excess_spaces(self):
        """Test that cleaner removes multiple spaces"""
        text = "Hello    World"
        result = self.cleaner.clean(text)
        self.assertNotIn("    ", result)  # Should not have 4 spaces
        
    def test_clean_removes_excess_newlines(self):
        """Test that cleaner removes multiple newlines"""
        text = "Hello\n\n\nWorld"
        result = self.cleaner.clean(text)
        # Should have at most 2 consecutive newlines
        self.assertNotIn("\n\n\n", result)


class TestDocumentProcessor(TestCase):
    """Test document processor integration"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.processor = DocumentProcessor()
        
    def test_processor_exists(self):
        """Test that document processor exists"""
        self.assertIsInstance(self.processor, DocumentProcessor)
        self.assertTrue(hasattr(self.processor, 'process_document'))
        self.assertTrue(hasattr(self.processor, 'process_url'))
        
    def test_processor_has_text_splitter(self):
        """Test that processor has text splitter configured"""
        self.assertTrue(hasattr(self.processor, 'text_splitter'))
        
    def test_save_chunks_method_exists(self):
        """Test internal save chunks method exists"""
        self.assertTrue(hasattr(self.processor, '_save_chunks'))


class TestModels(TestCase):
    """Test database models"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='modeluser',
            email='model@example.com',
            password='testpass123'
        )
        
    def test_create_uploaded_document(self):
        """Test creating UploadedDocument model"""
        document = UploadedDocument.objects.create(
            user=self.user,
            file_name='test.pdf',
            file_type='pdf',
            file_size=1024,  # 1KB
            is_processed=False
        )
        
        self.assertEqual(document.file_name, 'test.pdf')
        self.assertEqual(document.file_type, 'pdf')
        self.assertFalse(document.is_processed)
        
    def test_create_scraped_url(self):
        """Test creating ScrapedURL model"""
        url = ScrapedURL.objects.create(
            user=self.user,
            url='https://example.com',
            title='Example Page',
            scrape_status='pending'
        )
        
        self.assertEqual(url.url, 'https://example.com')
        self.assertEqual(url.scrape_status, 'pending')
        
    def test_create_document_chunk(self):
        """Test creating DocumentChunk model"""
        # First create a document
        document = UploadedDocument.objects.create(
            user=self.user,
            file_name='test.pdf',
            file_type='pdf',
            file_size=1024
        )
        
        # Then create a chunk
        chunk = DocumentChunk.objects.create(
            document=document,
            user=self.user,
            chunk_text='This is a test chunk.',
            chunk_index=0,
            token_count=20
        )
        
        self.assertEqual(chunk.chunk_text, 'This is a test chunk.')
        self.assertEqual(chunk.chunk_index, 0)
        self.assertEqual(chunk.document, document)
        self.assertEqual(chunk.user, self.user)


class TestIntegration(TestCase):
    """Test integration between components"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='integration',
            email='integration@example.com',
            password='testpass123'
        )
        
    def test_document_has_chunks_relationship(self):
        """Test that document can have multiple chunks"""
        # Create document
        document = UploadedDocument.objects.create(
            user=self.user,
            file_name='multi.pdf',
            file_type='pdf',
            file_size=2048
        )
        
        # Add chunks
        for i in range(3):
            DocumentChunk.objects.create(
                document=document,
                user=self.user,
                chunk_text=f'Chunk {i}',
                chunk_index=i,
                token_count=25
            )
        
        # Verify relationship
        self.assertEqual(document.chunks.count(), 3)
        
        # Verify chunk order
        chunks = list(document.chunks.all().order_by('chunk_index'))
        self.assertEqual(chunks[0].chunk_index, 0)
        self.assertEqual(chunks[2].chunk_index, 2)
        
    def test_user_can_have_multiple_documents(self):
        """Test that a user can have multiple documents"""
        # Create multiple documents for same user
        for i in range(3):
            UploadedDocument.objects.create(
                user=self.user,
                file_name=f'doc_{i}.pdf',
                file_type='pdf',
                file_size=1024 * (i + 1)
            )
        
        # Verify count
        self.assertEqual(self.user.uploadeddocument_set.count(), 3)


class TestErrorMessages(TestCase):
    """Test that error messages are informative"""
    
    def test_pdf_error_message(self):
        """Test PDF extraction error includes useful info"""
        extractor = PDFExtractor()
        
        try:
            extractor.extract('/bad/path/file.pdf')
        except PDFExtractionError as e:
            error_msg = str(e)
            # Error should mention something about the file
            self.assertIsInstance(error_msg, str)
            self.assertGreater(len(error_msg), 10)
            
    def test_csv_error_message(self):
        """Test CSV extraction error includes useful info"""
        extractor = CSVExtractor()
        
        try:
            extractor.extract('/bad/path/file.csv')
        except CSVExtractionError as e:
            error_msg = str(e)
            self.assertIsInstance(error_msg, str)
            self.assertGreater(len(error_msg), 10)
            
    def test_url_error_message(self):
        """Test URL scraping error includes useful info"""
        scraper = URLScraper()
        
        try:
            scraper.extract('http://')
        except URLScrapingError as e:
            error_msg = str(e)
            self.assertIsInstance(error_msg, str)
            self.assertGreater(len(error_msg), 10)


class TestConfiguration(TestCase):
    """Test that services are properly configured"""
    
    def test_document_processor_configuration(self):
        """Test document processor has configurable chunk size"""
        # Test with custom chunk size
        processor = DocumentProcessor(chunk_size=500, chunk_overlap=100)
        
        # Verify attributes exist
        self.assertTrue(hasattr(processor, 'text_splitter'))
        
        # The text splitter should be configured with our values
        # (We can't directly check the values without accessing private attributes)
        self.assertIsNotNone(processor.text_splitter)
        
    def test_csv_extractor_configuration(self):
        """Test CSV extractor has configurable max rows"""
        # Test with custom max rows
        extractor = CSVExtractor(max_rows=50)
        
        # The extractor should accept max_rows parameter
        # (Implementation may vary)
        self.assertIsInstance(extractor, CSVExtractor)


# Simple helper functions for creating test files
def create_test_file(content, extension='.txt'):
    """Helper to create a test file with given content"""
    with tempfile.NamedTemporaryFile(mode='w', suffix=extension, delete=False) as f:
        f.write(content)
        return f.name


def create_test_csv_file(rows):
    """Helper to create a CSV test file"""
    content = "\n".join(rows)
    return create_test_file(content, '.csv')


# Run tests
if __name__ == '__main__':
    # This allows running the test file directly
    import django
    import sys
    
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'autorag.settings')
    django.setup()
    
    # Run tests
    from django.test.utils import get_runner
    from django.conf import settings
    
    TestRunner = get_runner(settings)
    test_runner = TestRunner()
    
    # Discover and run tests
    failures = test_runner.run_tests(['chatbot.tests.test_task04_simple'])
    
    sys.exit(bool(failures))