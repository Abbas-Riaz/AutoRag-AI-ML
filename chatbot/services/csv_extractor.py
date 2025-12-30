import pandas as pd
import logging

logger = logging.getLogger(__name__)


class CSVExtractionError(Exception):
    """Custom exception for CSV extraction failures"""
    pass


class CSVExtractor:
    """Extract and format text from CSV files using pandas"""
    
    def __init__(self, max_rows=10000):
        """
        Initialize CSV extractor
        
        Args:
            max_rows: Maximum number of rows to process
        """
        self.max_rows = max_rows
    
    def extract(self, file_path: str) -> str:
        """
        Parse CSV and convert to readable text
        
        Args:
            file_path: Path to CSV file
            
        Returns:
            Formatted text representation of CSV
            
        Raises:
            CSVExtractionError: If parsing fails
        """
        try:
            # Read CSV with auto-detection
            df = pd.read_csv(file_path, nrows=self.max_rows)
            
            if df.empty:
                raise CSVExtractionError("CSV file is empty")
            
            # Convert to natural language format
            return self._dataframe_to_text(df)
            
        except pd.errors.EmptyDataError:
            raise CSVExtractionError("CSV file is empty")
        except pd.errors.ParserError as e:
            raise CSVExtractionError(f"Failed to parse CSV: {str(e)}")
        except Exception as e:
            raise CSVExtractionError(f"CSV extraction failed: {str(e)}")
    
    def _dataframe_to_text(self, df: pd.DataFrame) -> str:
        """
        Convert DataFrame to natural language text
        
        Example:
        name,age,city
        John,30,NYC
        
        Becomes:
        "Row 1: name is John, age is 30, city is NYC"
        """
        text_rows = []
        
        # Add header information
        columns = df.columns.tolist()
        text_rows.append(f"This data contains {len(df)} rows with columns: {', '.join(columns)}")
        text_rows.append("")  # Blank line
        
        # Convert each row to text
        for idx, row in df.iterrows():
            row_parts = []
            for col in columns:
                value = row[col]
                # Handle missing values
                if pd.isna(value):
                    value = "not provided"
                row_parts.append(f"{col} is {value}")
            
            text_rows.append(f"Row {idx + 1}: {', '.join(row_parts)}")
        
        return "\n".join(text_rows)