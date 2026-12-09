"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

admin.site.site_title = "Meshari Alrasheed"
admin.site.site_header = "Meshari Alrasheed"
admin.site.index_title = "Dashboard"

urlpatterns = [
    path("manage/", admin.site.urls),
    path("tinymce/", include("tinymce.urls")),
    path("api/v1/", include("apps.content.urls")),
    path("api/v1/", include("apps.site_content.urls")),
    path("api/v1/", include("apps.contact.urls")),
]

if settings.DEBUG:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
        path(
            "api/docs/",
            SpectacularSwaggerView.as_view(url_name="api-schema"),
            name="api-docs",
        ),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
