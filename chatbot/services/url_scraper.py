import requests
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


class ScrapingError(Exception):
    """Custom exception for scraping failures"""
    pass


class URLScraper:
    """Scrape and extract content from web pages using BeautifulSoup"""
    
    def __init__(self, timeout=10):
        """
        Initialize URL scraper
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'AutoRAG-Bot/1.0 (Educational Project)'
        }
    
    def scrape(self, url: str) -> str:
        """
        Fetch and extract main content from URL
        
        Args:
            url: Web address to scrape
            
        Returns:
            Cleaned main content text
            
        Raises:
            ScrapingError: If scraping fails
        """
        try:
            # Fetch HTML
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse HTML with BeautifulSoup
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Extract main content (removes ads, nav, footer)
            text = self._extract_main_content(soup)
            
            if not text or len(text) < 100:
                raise ScrapingError("Insufficient content extracted from URL")
            
            return text
            
        except requests.Timeout:
            raise ScrapingError("Request timed out")
        except requests.HTTPError as e:
            raise ScrapingError(f"HTTP error: {e.response.status_code}")
        except requests.RequestException as e:
            raise ScrapingError(f"Request failed: {str(e)}")
        except Exception as e:
            raise ScrapingError(f"Scraping failed: {str(e)}")
    
    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """
        Extract main text content from parsed HTML
        Removes nav, footer, scripts, ads for clean content
        
        Strategy:
        1. Remove unwanted elements
        2. Find main content container
        3. Extract clean text
        """
        # Remove unwanted elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe']):
            tag.decompose()
        
        # Try to find main content container (semantic HTML)
        main_content = (
            soup.find('article') or 
            soup.find('main') or 
            soup.find('div', class_='content') or
            soup.find('div', id='content') or
            soup.body
        )
        
        if not main_content:
            main_content = soup
        
        # Extract text
        text = main_content.get_text(separator='\n', strip=True)
        
        # Clean up whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)
        
        return text