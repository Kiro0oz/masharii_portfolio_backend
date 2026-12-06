"""Public read-only API views for podcasts, articles, books, and health."""

from django.db import connection
from django.db.models import Count, Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Article, Book, Podcast, SharePreview
from .serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    BookSerializer,
    PodcastDetailSerializer,
    PodcastListSerializer,
    SharePreviewSerializer,
)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class PodcastListView(generics.ListAPIView):
    """List all published podcasts ordered by display order."""

    serializer_class = PodcastListSerializer
    pagination_class = None

    def get_queryset(self):
        return (
            Podcast.objects.filter(is_published=True)
            .annotate(
                episode_count=Count(
                    "episodes", filter=Q(episodes__is_published=True)
                )
            )
            .order_by("order", "-created_at")
        )


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class PodcastDetailView(generics.RetrieveAPIView):
    """Retrieve a single published podcast and its published episodes."""

    serializer_class = PodcastDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Podcast.objects.filter(is_published=True)
            .annotate(
                episode_count=Count(
                    "episodes", filter=Q(episodes__is_published=True)
                )
            )
            .prefetch_related("episodes")
        )


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class ArticleListView(generics.ListAPIView):
    """Paginated list of published blog articles."""

    serializer_class = ArticleListSerializer

    def get_queryset(self):
        return Article.objects.filter(is_published=True).order_by(
            "order", "-published_at", "-created_at"
        )


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class ArticleDetailView(generics.RetrieveAPIView):
    """Retrieve a published article with sanitized HTML body and up to 3 related articles."""

    serializer_class = ArticleDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return Article.objects.filter(is_published=True)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class BookListView(generics.ListAPIView):
    """List all published Shalfa releases."""

    serializer_class = BookSerializer
    pagination_class = None

    def get_queryset(self):
        return Book.objects.filter(is_published=True).order_by(
            "order", "-published_at", "-created_at"
        )


def _normalize_section_path(raw_path: str | None) -> str:
    cleaned = (raw_path or "").strip()
    if not cleaned:
        return "/"
    if not cleaned.startswith("/"):
        cleaned = f"/{cleaned}"
    if len(cleaned) > 1:
        cleaned = cleaned.rstrip("/")
    return cleaned or "/"


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class SharePreviewListView(generics.ListAPIView):
    """List all active custom link-share previews configured in the dashboard."""

    serializer_class = SharePreviewSerializer
    pagination_class = None

    def get_queryset(self):
        return SharePreview.objects.filter(is_active=True).order_by("section")


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class SharePreviewBySectionView(APIView):
    """Retrieve the active custom link-share preview for a given section path."""

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="path",
                type=str,
                location=OpenApiParameter.QUERY,
                description="Website section path (e.g. /, /about, /blog, /work/media-events).",
                required=True,
            )
        ],
        responses={200: SharePreviewSerializer},
    )
    def get(self, request):
        raw = request.query_params.get("path") or request.query_params.get("section")
        if not raw:
            return Response(
                {"detail": "Missing 'path' query parameter."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        normalized = _normalize_section_path(raw)
        preview = SharePreview.objects.filter(section=normalized, is_active=True).first()
        if not preview:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            SharePreviewSerializer(preview, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.CharField()


class HealthCheckView(APIView):
    """Lightweight service and database health probe."""

    authentication_classes = []
    permission_classes = []

    @extend_schema(responses=HealthResponseSerializer)
    def get(self, request):
        connection.ensure_connection()
        return Response({"status": "ok", "database": "ok"}, status=status.HTTP_200_OK)
