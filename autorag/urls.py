from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from pathlib import Path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("users.urls")),
    path("chatbot/", include("chatbot.urls")),
    
]

# Serve static files during development
if settings.DEBUG:
    BASE_DIR = Path(__file__).resolve().parent.parent
    urlpatterns += static(
        settings.STATIC_URL, document_root=BASE_DIR / "users" / "static"
    )
