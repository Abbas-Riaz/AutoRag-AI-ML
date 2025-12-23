from django.db import models
from django.contrib.auth.models import User


class UploadedDocument(models.Model):
    """Stores uploaded PDF and CSV files with metadata"""

    FILE_TYPE_CHOICES = [
        ("pdf", "PDF"),
        ("csv", "CSV"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES)
    file_size = models.IntegerField()  # Size in bytes
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-uploaded_at"]
        indexes = [
            models.Index(fields=["user", "-uploaded_at"]),
            models.Index(fields=["is_processed"]),
        ]

    def __str__(self):
        return f"{self.file_name} - {self.user.username}"

    def delete(self, *args, **kwargs):
        """Delete file from storage when model is deleted"""
        self.file.delete()
        super().delete(*args, **kwargs)


class ScrapedURL(models.Model):
    """Stores URLs provided by users for content scraping"""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="urls")
    url = models.URLField(max_length=500)
    title = models.CharField(max_length=255, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)
    last_scraped = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    scrape_status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )

    class Meta:
        ordering = ["-added_at"]
        indexes = [
            models.Index(fields=["user", "-added_at"]),
        ]

    def __str__(self):
        return f"{self.url} - {self.user.username}"
