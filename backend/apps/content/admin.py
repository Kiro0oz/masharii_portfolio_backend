"""Admin registration for Podcast, Episode, Article, and Shalfa Book."""

from adminsortable2.admin import SortableAdminMixin, SortableStackedInline
from django.conf import settings
from django.contrib import admin
from django.utils.html import format_html

from .forms import (
    ArticleAdminForm,
    BookAdminForm,
    EpisodeInlineForm,
    PodcastAdminForm,
    SharePreviewAdminForm,
)
from .models import Article, Book, Episode, Podcast, SharePreview


def render_thumbnail(image_field, alt_text: str) -> str:
    if not image_field:
        return format_html('<span class="text-muted">—</span>')
    return format_html(
        '<img src="{}" alt="{}" class="admin-thumb" />',
        image_field.url,
        alt_text,
    )


@admin.action(description="Publish selected items")
def make_published(modeladmin, request, queryset):
    queryset.update(is_published=True)


@admin.action(description="Unpublish selected items")
def make_unpublished(modeladmin, request, queryset):
    queryset.update(is_published=False)


class EpisodeInline(SortableStackedInline):
    model = Episode
    form = EpisodeInlineForm
    extra = 0
    fields = (
        "title_ar",
        "title_en",
        "youtube_url",
        "youtube_id",
        "cover",
        "cover_preview",
        "edition_ar",
        "edition_en",
        "year",
        "is_published",
    )
    readonly_fields = ("youtube_id", "cover_preview")
    classes = ("episode-inline-group",)

    @admin.display(description="Cover preview")
    def cover_preview(self, obj: Episode) -> str:
        if obj.cover:
            url = obj.cover.url
        elif obj.youtube_id:
            url = f"https://i.ytimg.com/vi/{obj.youtube_id}/hqdefault.jpg"
        else:
            return format_html('<span class="text-muted small">No cover yet</span>')
        return format_html(
            '<img src="{}" alt="Episode cover" class="episode-cover-preview" />',
            url,
        )


@admin.register(Podcast)
class PodcastAdmin(SortableAdminMixin, admin.ModelAdmin):
    form = PodcastAdminForm
    inlines = [EpisodeInline]
    list_display = (
        "thumbnail",
        "name_en",
        "name_ar",
        "status",
        "episode_count",
        "is_published",
        "order",
        "site_link",
    )
    list_display_links = ("thumbnail", "name_en", "name_ar")
    list_editable = ("is_published",)
    list_filter = ("status", "is_published")
    search_fields = ("name_ar", "name_en", "slug", "company_name_ar", "company_name_en")
    prepopulated_fields = {"slug": ("name_en",)}
    actions = [make_published, make_unpublished]

    fieldsets = (
        (
            "Arabic (العربية) — Required",
            {
                "fields": (
                    "name_ar",
                    "description_ar",
                    "company_name_ar",
                    "director_caption_ar",
                ),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
                "description": "Required Arabic content. Every podcast must have both Arabic and English text.",
            },
        ),
        (
            "English — Required",
            {
                "fields": (
                    "name_en",
                    "description_en",
                    "company_name_en",
                    "director_caption_en",
                ),
                "classes": ("bilingual-fieldset", "bilingual-english"),
                "description": "Required English content. Every podcast must have both Arabic and English text.",
            },
        ),
        (
            "Media & Publishing",
            {
                "fields": (
                    "slug",
                    "status",
                    "logo",
                    "company_logo",
                    "director_photo",
                    "is_published",
                    "order",
                ),
            },
        ),
    )

    class Media:
        js = ("admin/js/youtube_preview.js",)

    @admin.display(description="Logo")
    def thumbnail(self, obj: Podcast) -> str:
        return render_thumbnail(obj.logo, obj.name_en)

    @admin.display(description="Episodes")
    def episode_count(self, obj: Podcast) -> int:
        return obj.episodes.count()

    @admin.display(description="On site")
    def site_link(self, obj: Podcast) -> str:
        url = self.view_on_site(obj)
        return format_html('<a href="{}" target="_blank" rel="noopener">View ↗</a>', url)

    def view_on_site(self, obj: Podcast) -> str:
        return f"{settings.SITE_URL}/podcasts/{obj.slug}"


@admin.register(Article)
class ArticleAdmin(SortableAdminMixin, admin.ModelAdmin):
    form = ArticleAdminForm
    list_display = (
        "thumbnail",
        "title_en",
        "title_ar",
        "published_at",
        "reading_minutes",
        "is_published",
        "order",
        "site_link",
    )
    list_display_links = ("thumbnail", "title_en", "title_ar")
    list_editable = ("is_published",)
    list_filter = ("is_published", "published_at")
    search_fields = ("title_ar", "title_en", "slug", "excerpt_ar", "excerpt_en")
    prepopulated_fields = {"slug": ("title_en",)}
    readonly_fields = ("reading_minutes", "created_at", "updated_at")
    actions = [make_published, make_unpublished]

    fieldsets = (
        (
            "Arabic (العربية) — Required",
            {
                "fields": ("title_ar", "excerpt_ar", "body_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
                "description": "Required Arabic article content (right-to-left).",
            },
        ),
        (
            "English — Required",
            {
                "fields": ("title_en", "excerpt_en", "body_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
                "description": "Required English article content (left-to-right).",
            },
        ),
        (
            "Media & Publishing",
            {
                "fields": (
                    "slug",
                    "cover",
                    "published_at",
                    "reading_minutes",
                    "is_published",
                    "order",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @admin.display(description="Cover")
    def thumbnail(self, obj: Article) -> str:
        return render_thumbnail(obj.cover, obj.title_en)

    @admin.display(description="On site")
    def site_link(self, obj: Article) -> str:
        url = self.view_on_site(obj)
        return format_html('<a href="{}" target="_blank" rel="noopener">View ↗</a>', url)

    def view_on_site(self, obj: Article) -> str:
        return f"{settings.SITE_URL}/blog/{obj.slug}"


@admin.register(Book)
class BookAdmin(SortableAdminMixin, admin.ModelAdmin):
    form = BookAdminForm
    list_display = (
        "thumbnail",
        "title_en",
        "title_ar",
        "published_at",
        "is_published",
        "order",
        "site_link",
    )
    list_display_links = ("thumbnail", "title_en", "title_ar")
    list_editable = ("is_published",)
    list_filter = ("is_published", "published_at")
    search_fields = ("title_ar", "title_en", "subtitle_ar", "subtitle_en")
    actions = [make_published, make_unpublished]

    fieldsets = (
        (
            "Arabic (العربية) — Required",
            {
                "fields": ("title_ar", "subtitle_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
                "description": "Required Arabic Shalfa book title and optional subtitle.",
            },
        ),
        (
            "English — Required",
            {
                "fields": ("title_en", "subtitle_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
                "description": "Required English Shalfa book title and optional subtitle.",
            },
        ),
        (
            "Files & Publishing",
            {
                "fields": (
                    "cover",
                    "spine",
                    "pdf_file",
                    "url",
                    "published_at",
                    "is_published",
                    "order",
                ),
            },
        ),
    )

    @admin.display(description="Cover")
    def thumbnail(self, obj: Book) -> str:
        return render_thumbnail(obj.cover, obj.title_en)

    @admin.display(description="On site")
    def site_link(self, obj: Book) -> str:
        url = self.view_on_site(obj)
        return format_html('<a href="{}" target="_blank" rel="noopener">View ↗</a>', url)

    def view_on_site(self, obj: Book) -> str:
        return f"{settings.SITE_URL}/#shalfa"


@admin.register(SharePreview)
class SharePreviewAdmin(admin.ModelAdmin):
    form = SharePreviewAdminForm
    list_display = (
        "thumbnail",
        "section",
        "title_en",
        "title_ar",
        "is_active",
        "updated_at",
        "site_link",
    )
    list_display_links = ("thumbnail", "section")
    list_editable = ("is_active",)
    list_filter = ("is_active",)
    search_fields = ("section", "title_ar", "title_en")
    readonly_fields = ("image_preview", "created_at", "updated_at")

    fieldsets = (
        (
            "Section & Preview Image",
            {
                "fields": (
                    "section",
                    "image",
                    "image_preview",
                    "is_active",
                ),
                "description": "Choose a website section and upload the image shown when sharing its link on WhatsApp, X, or Telegram.",
            },
        ),
        (
            "Optional Arabic Override (العربية)",
            {
                "fields": ("title_ar", "description_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
                "description": "Optional custom Arabic title and description. If filled, the English fields below must also be filled.",
            },
        ),
        (
            "Optional English Override",
            {
                "fields": ("title_en", "description_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
                "description": "Optional custom English title and description.",
            },
        ),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),
            },
        ),
    )

    @admin.display(description="Image")
    def thumbnail(self, obj: SharePreview) -> str:
        return render_thumbnail(obj.image, obj.get_section_display())

    @admin.display(description="Current preview")
    def image_preview(self, obj: SharePreview) -> str:
        if not obj or not obj.image:
            return format_html('<span class="text-muted small">No image uploaded yet</span>')
        return format_html(
            '<img src="{}" alt="{}" style="max-width: 360px; max-height: 200px; border-radius: 8px; border: 1px solid #e4e4e7;" />',
            obj.image.url,
            obj.get_section_display(),
        )

    @admin.display(description="On site")
    def site_link(self, obj: SharePreview) -> str:
        url = self.view_on_site(obj)
        return format_html('<a href="{}" target="_blank" rel="noopener">View ↗</a>', url)

    def view_on_site(self, obj: SharePreview) -> str:
        path = obj.section if obj.section.startswith("/") else f"/{obj.section}"
        return f"{settings.SITE_URL}{path}"
