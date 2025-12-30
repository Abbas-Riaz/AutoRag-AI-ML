import re
import unicodedata


class TextCleaner:
    """Clean and normalize extracted text"""

    @staticmethod
    def clean(text: str) -> str:
        """
        Clean and normalize text

        Args:
            text: Raw text to clean

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Normalize unicode characters
        text = unicodedata.normalize("NFKD", text)

        # Remove control characters
        text = "".join(
            char for char in text if not unicodedata.category(char).startswith("C")
        )

        # Remove excessive whitespace
        text = re.sub(r"[ \t]+", " ", text)

        # Normalize line breaks (max 2 consecutive)
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove common PDF artifacts
        text = re.sub(r"Page \d+", "", text)
        text = re.sub(r"\d+ of \d+", "", text)

        # Strip leading/trailing whitespace
        text = text.strip()

        return text
