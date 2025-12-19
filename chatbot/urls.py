from django.urls import path
from . import views

urlpatterns = [
    # Upload endpoint (handles both PDF and CSV)
    path(
        "upload/<str:file_type>/",
        views.UploadDocumentView.as_view(),
        name="upload-document",
    ),
    # URL submission
    path("add-url/", views.AddURLView.as_view(), name="add-url"),
    # List and detail endpoints
    path("uploads/", views.ListUploadsView.as_view(), name="list-uploads"),
    path(
        "uploads/<int:pk>/", views.DocumentDetailView.as_view(), name="document-detail"
    ),
    # Delete endpoints
    path(
        "delete/<str:upload_type>/<int:pk>/",
        views.DeleteUploadView.as_view(),
        name="delete-upload",
    ),
]
