"""URL routes for content and health endpoints under /api/v1/."""

from django.urls import path

from .views import (
    ArticleDetailView,
    ArticleListView,
    BookListView,
    HealthCheckView,
    PodcastDetailView,
    PodcastListView,
    SharePreviewBySectionView,
    SharePreviewListView,
)

urlpatterns = [
    path("podcasts/", PodcastListView.as_view(), name="podcast-list"),
    path("podcasts/<str:slug>/", PodcastDetailView.as_view(), name="podcast-detail"),
    path("articles/", ArticleListView.as_view(), name="article-list"),
    path("articles/<str:slug>/", ArticleDetailView.as_view(), name="article-detail"),
    path("books/", BookListView.as_view(), name="book-list"),
    path("share-previews/", SharePreviewListView.as_view(), name="share-preview-list"),
    path(
        "share-previews/by-section/",
        SharePreviewBySectionView.as_view(),
        name="share-preview-by-section",
    ),
    path("health/", HealthCheckView.as_view(), name="health-check"),
]
