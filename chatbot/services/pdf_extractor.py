import pdfplumber
import pypdf
import logging

logger = logging.getLogger(__name__)


class PDFExtractionError(Exception):
    """Custom exception for PDF extraction failures"""
    pass


class PDFExtractor:
    """Extract text from PDF files using pdfplumber"""
    
    def extract(self, file_path: str) -> str:
        """
        Extract all text from PDF file
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text as string
            
        Raises:
            PDFExtractionError: If extraction fails
        """
        try:
            # Try pdfplumber first (best for complex PDFs)
            return self._extract_with_pdfplumber(file_path)
        except Exception as e:
            logger.warning(f"pdfplumber failed, trying pypdf: {e}")
            try:
                # Fallback to pypdf
                return self._extract_with_pypdf(file_path)
            except Exception as e2:
                logger.error(f"Both PDF extractors failed: {e2}")
                raise PDFExtractionError(f"Failed to extract PDF: {str(e2)}")
    
    def _extract_with_pdfplumber(self, file_path: str) -> str:
        """Extract using pdfplumber (handles tables/layout well)"""
        text_content = []
        
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
        
        if not text_content:
            raise PDFExtractionError("No text extracted from PDF")
        
        return "\n\n".join(text_content)
    
    def _extract_with_pypdf(self, file_path: str) -> str:
        """Extract using pypdf (fallback)"""
        text_content = []
        
        with open(file_path, 'rb') as file:
            pdf_reader = pypdf.PdfReader(file)
            
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_content.append(text)
        
        if not text_content:
            raise PDFExtractionError("No text extracted from PDF")
        
        return "\n\n".join(text_content)