"""Content models: Podcast, Episode, Article, Book (Shalfa release)."""

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .validators import (
    compute_reading_minutes,
    extract_youtube_id,
    sanitize_article_html,
    strip_exif_from_image_field,
    validate_bilingual_pair,
    validate_image_file,
    validate_pdf_file,
)


class TimestampedOrderedModel(models.Model):
    """Common fields shared across Podcast, Episode, Article, and Book."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_published = models.BooleanField(
        "Published",
        default=True,
        help_text="Uncheck to hide this item from the public website.",
    )
    order = models.PositiveIntegerField(
        "Display order",
        default=0,
        db_index=True,
        help_text="Lower numbers appear first.",
    )

    class Meta:
        abstract = True


def validate_logo_image(value):
    validate_image_file(value, min_width=64, min_height=64)


def validate_cover_image(value):
    validate_image_file(value, min_width=100, min_height=100)


class Podcast(TimestampedOrderedModel):
    """Podcast show managed from the dashboard."""

    class Status(models.TextChoices):
        LIVE = "live", "Live"
        SOON = "soon", "Coming Soon (قريبًا)"

    slug = models.SlugField(
        "URL slug",
        max_length=120,
        unique=True,
        allow_unicode=True,
        help_text="Unique web address identifier (e.g. the-podcast-track).",
    )
    name_ar = models.CharField(
        "Arabic title",
        max_length=200,
        help_text="Show title shown on the Arabic site.",
    )
    name_en = models.CharField(
        "English title",
        max_length=200,
        help_text="Show title shown on the English site.",
    )
    description_ar = models.TextField(
        "Arabic description",
        help_text="Shown when visitors tap the podcast logo in Arabic.",
    )
    description_en = models.TextField(
        "English description",
        help_text="Shown when visitors tap the podcast logo in English.",
    )
    company_name_ar = models.CharField(
        "Producing company (Arabic)",
        max_length=200,
        blank=True,
        help_text="Optional producing organization name in Arabic.",
    )
    company_name_en = models.CharField(
        "Producing company (English)",
        max_length=200,
        blank=True,
        help_text="Optional producing organization name in English.",
    )
    logo = models.ImageField(
        "Show logo / cover",
        upload_to="podcasts/logos/",
        validators=[validate_logo_image],
        help_text="Square JPG, PNG, or WebP image (max 8 MB).",
    )
    company_logo = models.ImageField(
        "Company logo",
        upload_to="podcasts/company_logos/",
        blank=True,
        null=True,
        validators=[validate_logo_image],
        help_text="Optional producing company logo (JPG, PNG, or WebP, max 8 MB).",
    )
    director_photo = models.ImageField(
        "Host with director photo",
        upload_to="podcasts/directors/",
        blank=True,
        null=True,
        validators=[validate_cover_image],
        help_text="Optional behind-the-scenes photo with the director.",
    )
    director_caption_ar = models.CharField(
        "Director photo caption (Arabic)",
        max_length=300,
        blank=True,
        help_text="Optional Arabic caption shown beside the director photo.",
    )
    director_caption_en = models.CharField(
        "Director photo caption (English)",
        max_length=300,
        blank=True,
        help_text="Optional English caption shown beside the director photo.",
    )
    status = models.CharField(
        "Status",
        max_length=10,
        choices=Status.choices,
        default=Status.LIVE,
        help_text="Choose 'Coming Soon' to show the 'قريبًا' badge without clickable links.",
    )

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Podcast"
        verbose_name_plural = "Podcasts"

    def __str__(self) -> str:
        return f"{self.name_en} / {self.name_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(
            validate_bilingual_pair(
                self.name_ar,
                self.name_en,
                field_label="title",
                ar_field="name_ar",
                en_field="name_en",
                required=True,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.description_ar,
                self.description_en,
                field_label="description",
                ar_field="description_ar",
                en_field="description_en",
                required=True,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.company_name_ar,
                self.company_name_en,
                field_label="company name",
                ar_field="company_name_ar",
                en_field="company_name_en",
                required=False,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.director_caption_ar,
                self.director_caption_en,
                field_label="director caption",
                ar_field="director_caption_ar",
                en_field="director_caption_en",
                required=False,
            )
        )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.logo)
        strip_exif_from_image_field(self.company_logo)
        strip_exif_from_image_field(self.director_photo)
        super().save(*args, **kwargs)


class Episode(TimestampedOrderedModel):
    """Individual podcast episode belonging to a Podcast."""

    podcast = models.ForeignKey(
        Podcast,
        on_delete=models.CASCADE,
        related_name="episodes",
        verbose_name="Podcast",
    )
    title_ar = models.CharField(
        "Arabic episode title",
        max_length=200,
        blank=True,
        help_text="Optional, but if filled both Arabic and English titles are required.",
    )
    title_en = models.CharField(
        "English episode title",
        max_length=200,
        blank=True,
        help_text="Optional, but if filled both Arabic and English titles are required.",
    )
    youtube_url = models.URLField(
        "YouTube link",
        max_length=300,
        blank=True,
        help_text="Paste a youtube.com/watch?v=..., youtu.be/..., or youtube.com/shorts/... link.",
    )
    youtube_id = models.CharField(
        "YouTube video ID",
        max_length=20,
        blank=True,
        null=True,
        editable=False,
    )
    cover = models.ImageField(
        "Episode cover",
        upload_to="podcasts/episodes/",
        blank=True,
        null=True,
        validators=[validate_cover_image],
        help_text="Optional custom cover image (defaults to YouTube thumbnail if blank).",
    )
    edition_ar = models.CharField(
        "Edition / Season (Arabic)",
        max_length=100,
        blank=True,
        help_text="Optional season or event label in Arabic (e.g. الموسم ١).",
    )
    edition_en = models.CharField(
        "Edition / Season (English)",
        max_length=100,
        blank=True,
        help_text="Optional season or event label in English (e.g. Season 1).",
    )
    year = models.CharField(
        "Release year",
        max_length=10,
        blank=True,
        help_text="Optional year label (e.g. 2025).",
    )

    class Meta:
        ordering = ["order", "created_at"]
        verbose_name = "Episode"
        verbose_name_plural = "Episodes"
        constraints = [
            models.UniqueConstraint(
                fields=["podcast", "youtube_id"],
                condition=Q(youtube_id__isnull=False) & ~Q(youtube_id=""),
                name="unique_episode_youtube_per_podcast",
            )
        ]

    def __str__(self) -> str:
        label = self.title_en or self.title_ar or self.youtube_id or f"Episode #{self.pk}"
        return f"{self.podcast.name_en} — {label}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(
            validate_bilingual_pair(
                self.title_ar,
                self.title_en,
                field_label="episode title",
                ar_field="title_ar",
                en_field="title_en",
                required=False,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.edition_ar,
                self.edition_en,
                field_label="edition label",
                ar_field="edition_ar",
                en_field="edition_en",
                required=False,
            )
        )

        if self.youtube_url and self.youtube_url.strip():
            try:
                self.youtube_id = extract_youtube_id(self.youtube_url)
            except ValidationError as exc:
                errors["youtube_url"] = exc.messages[0]
        else:
            self.youtube_id = None
            if not self.cover:
                errors["youtube_url"] = "Provide either a YouTube link or an episode cover image."

        if (
            self.podcast_id
            and self.youtube_id
            and Episode.objects.filter(podcast_id=self.podcast_id, youtube_id=self.youtube_id)
            .exclude(pk=self.pk)
            .exists()
        ):
            errors["youtube_url"] = "This YouTube video is already added to this podcast."

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.youtube_url and self.youtube_url.strip():
            self.youtube_id = extract_youtube_id(self.youtube_url)
        else:
            self.youtube_id = None
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class Article(TimestampedOrderedModel):
    """Blog article with sanitized bilingual HTML bodies."""

    slug = models.SlugField(
        "URL slug",
        max_length=140,
        unique=True,
        allow_unicode=True,
        help_text="Unique web address identifier (e.g. work-loyalty-lie).",
    )
    title_ar = models.CharField(
        "Arabic title",
        max_length=250,
        help_text="Headline displayed in Arabic.",
    )
    title_en = models.CharField(
        "English title",
        max_length=250,
        help_text="Headline displayed in English.",
    )
    excerpt_ar = models.TextField(
        "Arabic excerpt",
        help_text="Short 1-2 sentence summary shown on blog cards.",
    )
    excerpt_en = models.TextField(
        "English excerpt",
        help_text="Short 1-2 sentence summary shown on blog cards.",
    )
    body_ar = models.TextField(
        "Arabic article body",
        help_text="Full article content in Arabic (RTL).",
    )
    body_en = models.TextField(
        "English article body",
        help_text="Full article content in English (LTR).",
    )
    cover = models.ImageField(
        "Cover image",
        upload_to="articles/covers/",
        validators=[validate_cover_image],
        help_text="Landscape JPG, PNG, or WebP cover image (max 8 MB).",
    )
    published_at = models.DateField(
        "Publish date",
        default=timezone.localdate,
        help_text="Date displayed in the article header.",
    )
    reading_minutes = models.PositiveIntegerField(
        "Reading time (minutes)",
        default=1,
        editable=False,
        help_text="Calculated automatically from article word count.",
    )

    class Meta:
        ordering = ["order", "-published_at", "-created_at"]
        verbose_name = "Article"
        verbose_name_plural = "Articles"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(
            validate_bilingual_pair(
                self.title_ar,
                self.title_en,
                field_label="title",
                ar_field="title_ar",
                en_field="title_en",
                required=True,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.excerpt_ar,
                self.excerpt_en,
                field_label="excerpt",
                ar_field="excerpt_ar",
                en_field="excerpt_en",
                required=True,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.body_ar,
                self.body_en,
                field_label="article body",
                ar_field="body_ar",
                en_field="body_en",
                required=True,
                is_html=True,
            )
        )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.body_ar = sanitize_article_html(self.body_ar)
        self.body_en = sanitize_article_html(self.body_en)
        self.reading_minutes = compute_reading_minutes(self.body_ar, self.body_en)
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class Book(TimestampedOrderedModel):
    """Shalfa book / editorial PDF release."""

    title_ar = models.CharField(
        "Arabic title",
        max_length=250,
        help_text="Book title shown on the spine and card in Arabic.",
    )
    title_en = models.CharField(
        "English title",
        max_length=250,
        help_text="Book title shown on the spine and card in English.",
    )
    subtitle_ar = models.CharField(
        "Arabic subtitle",
        max_length=300,
        blank=True,
        help_text="Optional short Arabic description shown in the popover.",
    )
    subtitle_en = models.CharField(
        "English subtitle",
        max_length=300,
        blank=True,
        help_text="Optional short English description shown in the popover.",
    )
    cover = models.ImageField(
        "Cover image",
        upload_to="books/covers/",
        validators=[validate_cover_image],
        help_text="Book cover JPG, PNG, or WebP image (max 8 MB).",
    )
    spine = models.ImageField(
        "Spine image",
        upload_to="books/spines/",
        blank=True,
        null=True,
        validators=[validate_logo_image],
        help_text="Optional custom spine artwork.",
    )
    pdf_file = models.FileField(
        "PDF file",
        upload_to="books/pdfs/",
        blank=True,
        null=True,
        validators=[validate_pdf_file],
        help_text="Upload the PDF release file (or provide an external link below).",
    )
    url = models.URLField(
        "External URL",
        max_length=500,
        blank=True,
        help_text="Optional link opened when clicking the book (used if no PDF file is uploaded).",
    )
    published_at = models.DateField(
        "Publish date",
        default=timezone.localdate,
    )

    class Meta:
        ordering = ["order", "-published_at", "-created_at"]
        verbose_name = "Shalfa Book"
        verbose_name_plural = "Shalfa Books"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(
            validate_bilingual_pair(
                self.title_ar,
                self.title_en,
                field_label="title",
                ar_field="title_ar",
                en_field="title_en",
                required=True,
            )
        )
        errors.update(
            validate_bilingual_pair(
                self.subtitle_ar,
                self.subtitle_en,
                field_label="subtitle",
                ar_field="subtitle_ar",
                en_field="subtitle_en",
                required=False,
            )
        )
        if not self.pdf_file and not (self.url and self.url.strip()):
            errors["url"] = "Upload a PDF file or enter an external URL for this book."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.cover)
        strip_exif_from_image_field(self.spine)
        super().save(*args, **kwargs)
