

from django.contrib import admin
from django.urls import path, include
from evidence import views as evidence_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('media/<path:file_path>', evidence_views.serve_evidence_by_path, name='private_evidence_media'),
    path('', include('evidence.urls')),
]