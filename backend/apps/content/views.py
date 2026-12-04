"""Public read-only API views for podcasts, articles, books, and health."""

from django.db import connection
from django.db.models import Count, Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Article, Book, Podcast
from .serializers import (
    ArticleDetailSerializer,
    ArticleListSerializer,
    BookSerializer,
    PodcastDetailSerializer,
    PodcastListSerializer,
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
