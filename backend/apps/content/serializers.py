"""DRF serializers for public content endpoints."""

import nh3
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Article, Book, Episode, Podcast, SharePreview


def absolute_file_url(request, field) -> str | None:
    if not field:
        return None
    url = field.url
    if request is not None:
        return request.build_absolute_uri(url)
    return url


class EpisodeSerializer(serializers.ModelSerializer):
    title_ar = serializers.SerializerMethodField()
    title_en = serializers.SerializerMethodField()
    edition_ar = serializers.SerializerMethodField()
    edition_en = serializers.SerializerMethodField()
    year = serializers.SerializerMethodField()
    youtube_id = serializers.SerializerMethodField()
    cover = serializers.SerializerMethodField()

    class Meta:
        model = Episode
        fields = [
            "id",
            "title_ar",
            "title_en",
            "youtube_id",
            "cover",
            "edition_ar",
            "edition_en",
            "year",
            "order",
        ]

    def get_title_ar(self, obj: Episode) -> str:
        return obj.title_ar or ""

    def get_title_en(self, obj: Episode) -> str:
        return obj.title_en or ""

    def get_edition_ar(self, obj: Episode) -> str:
        return obj.edition_ar or ""

    def get_edition_en(self, obj: Episode) -> str:
        return obj.edition_en or ""

    def get_year(self, obj: Episode) -> str:
        return obj.year or ""

    def get_youtube_id(self, obj: Episode) -> str:
        return obj.youtube_id or ""

    def get_cover(self, obj: Episode) -> str | None:
        request = self.context.get("request")
        if obj.cover:
            return absolute_file_url(request, obj.cover)
        if obj.youtube_id:
            return f"https://i.ytimg.com/vi/{obj.youtube_id}/hqdefault.jpg"
        return None


class PodcastListSerializer(serializers.ModelSerializer):
    logo = serializers.SerializerMethodField()
    company_logo = serializers.SerializerMethodField()
    company_name_ar = serializers.SerializerMethodField()
    company_name_en = serializers.SerializerMethodField()
    episode_count = serializers.IntegerField(read_only=True)
    no_links = serializers.SerializerMethodField()

    class Meta:
        model = Podcast
        fields = [
            "slug",
            "name_ar",
            "name_en",
            "description_ar",
            "description_en",
            "company_name_ar",
            "company_name_en",
            "logo",
            "company_logo",
            "status",
            "no_links",
            "episode_count",
            "order",
        ]

    def get_logo(self, obj: Podcast) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.logo)

    def get_company_logo(self, obj: Podcast) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.company_logo)

    def get_company_name_ar(self, obj: Podcast) -> str:
        return obj.company_name_ar or ""

    def get_company_name_en(self, obj: Podcast) -> str:
        return obj.company_name_en or ""

    def get_no_links(self, obj: Podcast) -> bool:
        return obj.status == Podcast.Status.SOON


class PodcastDetailSerializer(PodcastListSerializer):
    director_photo = serializers.SerializerMethodField()
    director_caption_ar = serializers.SerializerMethodField()
    director_caption_en = serializers.SerializerMethodField()
    episodes = serializers.SerializerMethodField()

    class Meta(PodcastListSerializer.Meta):
        fields = PodcastListSerializer.Meta.fields + [
            "director_photo",
            "director_caption_ar",
            "director_caption_en",
            "episodes",
        ]

    def get_director_photo(self, obj: Podcast) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.director_photo)

    def get_director_caption_ar(self, obj: Podcast) -> str:
        return obj.director_caption_ar or ""

    def get_director_caption_en(self, obj: Podcast) -> str:
        return obj.director_caption_en or ""

    @extend_schema_field(EpisodeSerializer(many=True))
    def get_episodes(self, obj: Podcast) -> list[dict]:
        qs = obj.episodes.filter(is_published=True).order_by("order", "created_at")
        return EpisodeSerializer(qs, many=True, context=self.context).data


class ArticleListSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = [
            "slug",
            "title_ar",
            "title_en",
            "excerpt_ar",
            "excerpt_en",
            "cover",
            "published_at",
            "reading_minutes",
            "order",
        ]

    def get_cover(self, obj: Article) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.cover)


class ArticleDetailSerializer(ArticleListSerializer):
    body_ar = serializers.SerializerMethodField()
    body_en = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + [
            "body_ar",
            "body_en",
            "related",
        ]

    def get_body_ar(self, obj: Article) -> str:
        return nh3.clean(obj.body_ar)

    def get_body_en(self, obj: Article) -> str:
        return nh3.clean(obj.body_en)

    @extend_schema_field(ArticleListSerializer(many=True))
    def get_related(self, obj: Article) -> list[dict]:
        qs = (
            Article.objects.filter(is_published=True)
            .exclude(pk=obj.pk)
            .order_by("order", "-published_at", "-created_at")[:3]
        )
        return ArticleListSerializer(qs, many=True, context=self.context).data


class BookSerializer(serializers.ModelSerializer):
    subtitle_ar = serializers.SerializerMethodField()
    subtitle_en = serializers.SerializerMethodField()
    cover = serializers.SerializerMethodField()
    spine = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = [
            "id",
            "title_ar",
            "title_en",
            "subtitle_ar",
            "subtitle_en",
            "cover",
            "spine",
            "url",
            "published_at",
            "order",
        ]

    def get_subtitle_ar(self, obj: Book) -> str:
        return obj.subtitle_ar or ""

    def get_subtitle_en(self, obj: Book) -> str:
        return obj.subtitle_en or ""

    def get_cover(self, obj: Book) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.cover)

    def get_spine(self, obj: Book) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.spine)

    def get_url(self, obj: Book) -> str:
        if obj.pdf_file:
            return absolute_file_url(self.context.get("request"), obj.pdf_file) or ""
        return obj.url or ""


class SharePreviewSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()
    title_ar = serializers.SerializerMethodField()
    title_en = serializers.SerializerMethodField()
    description_ar = serializers.SerializerMethodField()
    description_en = serializers.SerializerMethodField()

    class Meta:
        model = SharePreview
        fields = [
            "section",
            "image",
            "title_ar",
            "title_en",
            "description_ar",
            "description_en",
        ]

    def get_image(self, obj: SharePreview) -> str | None:
        return absolute_file_url(self.context.get("request"), obj.image)

    def get_title_ar(self, obj: SharePreview) -> str:
        return obj.title_ar or ""

    def get_title_en(self, obj: SharePreview) -> str:
        return obj.title_en or ""

    def get_description_ar(self, obj: SharePreview) -> str:
        return obj.description_ar or ""

    def get_description_en(self, obj: SharePreview) -> str:
        return obj.description_en or ""
