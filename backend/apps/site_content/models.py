"""Phase 2 models: full CMS control over Site Settings, Home, About, and Work sections."""

from django.core.exceptions import ValidationError
from django.db import models

from apps.content.models import TimestampedOrderedModel
from apps.content.validators import (
    strip_exif_from_image_field,
    validate_bilingual_pair,
    validate_image_file,
    validate_logo_or_svg_file,
)


def validate_site_image(value):
    validate_image_file(value, min_width=16, min_height=16)


class SiteSettings(models.Model):
    """Singleton model for global branding, navigation labels, hero assets, and contact info."""

    # Identity & Hero
    name_ar = models.CharField("Site name (Arabic)", max_length=120)
    name_en = models.CharField("Site name (English)", max_length=120)
    tagline_ar = models.CharField("Tagline (Arabic)", max_length=300)
    tagline_en = models.CharField("Tagline (English)", max_length=300)
    hero_caption_ar = models.CharField("Hero ticker caption (Arabic)", max_length=250)
    hero_caption_en = models.CharField("Hero ticker caption (English)", max_length=250)
    hero_banner_text_ar = models.CharField("Hero Shalfa card label (Arabic)", max_length=150)
    hero_banner_text_en = models.CharField("Hero Shalfa card label (English)", max_length=150)

    logo_dark = models.ImageField("Header logo (dark)", upload_to="site/brand/", validators=[validate_site_image])
    logo_light = models.ImageField("Footer logo (light)", upload_to="site/brand/", validators=[validate_site_image])
    hero_bg = models.ImageField("Hero background photo", upload_to="site/hero/", validators=[validate_site_image])
    hero_stamp = models.ImageField("Hero stamp image", upload_to="site/brand/", validators=[validate_site_image])
    hero_note_bg = models.ImageField("Hero torn-note background", upload_to="site/brand/", validators=[validate_site_image])
    hero_book_cover = models.ImageField("Hero floating Shalfa book cover", upload_to="site/hero/", validators=[validate_site_image])

    # Navigation labels
    nav_home_ar = models.CharField("Nav: Home (Arabic)", max_length=60, default="الرئيسية")
    nav_home_en = models.CharField("Nav: Home (English)", max_length=60, default="Home")
    nav_about_ar = models.CharField("Nav: About (Arabic)", max_length=60, default="عن مشاري")
    nav_about_en = models.CharField("Nav: About (English)", max_length=60, default="About")
    nav_work_ar = models.CharField("Nav: Experience (Arabic)", max_length=60, default="الخبرات المهنية")
    nav_work_en = models.CharField("Nav: Experience (English)", max_length=60, default="Experience")
    nav_podcasts_ar = models.CharField("Nav: Podcasts (Arabic)", max_length=60, default="البودكاست")
    nav_podcasts_en = models.CharField("Nav: Podcasts (English)", max_length=60, default="Podcasts")
    nav_blog_ar = models.CharField("Nav: Blog (Arabic)", max_length=60, default="مدونات")
    nav_blog_en = models.CharField("Nav: Blog (English)", max_length=60, default="Blog")
    nav_contact_ar = models.CharField("Nav: Contact (Arabic)", max_length=60, default="تواصل معنا")
    nav_contact_en = models.CharField("Nav: Contact (English)", max_length=60, default="Contact")

    # Contact & Footer
    contact_heading_ar = models.CharField("Contact heading (Arabic)", max_length=250)
    contact_heading_en = models.CharField("Contact heading (English)", max_length=250)
    contact_subtitle_ar = models.CharField("Contact badge (Arabic)", max_length=120)
    contact_subtitle_en = models.CharField("Contact badge (English)", max_length=120)
    contact_email = models.EmailField("Public contact email")
    whatsapp_number = models.CharField("WhatsApp display number", max_length=40)
    whatsapp_url = models.URLField("WhatsApp link URL")
    email_label_ar = models.CharField("Email label (Arabic)", max_length=80)
    email_label_en = models.CharField("Email label (English)", max_length=80)
    whatsapp_label_ar = models.CharField("WhatsApp label (Arabic)", max_length=80)
    whatsapp_label_en = models.CharField("WhatsApp label (English)", max_length=80)
    form_title_ar = models.CharField("Contact form title (Arabic)", max_length=120)
    form_title_en = models.CharField("Contact form title (English)", max_length=120)
    name_label_ar = models.CharField("Name label (Arabic)", max_length=80)
    name_label_en = models.CharField("Name label (English)", max_length=80)
    phone_label_ar = models.CharField("Phone label (Arabic)", max_length=80)
    phone_label_en = models.CharField("Phone label (English)", max_length=80)
    subject_label_ar = models.CharField("Subject label (Arabic)", max_length=80)
    subject_label_en = models.CharField("Subject label (English)", max_length=80)
    message_label_ar = models.CharField("Message label (Arabic)", max_length=80)
    message_label_en = models.CharField("Message label (English)", max_length=80)
    submit_label_ar = models.CharField("Submit button label (Arabic)", max_length=80)
    submit_label_en = models.CharField("Submit button label (English)", max_length=80)
    draft_notice_ar = models.CharField("Form notice (Arabic)", max_length=250)
    draft_notice_en = models.CharField("Form notice (English)", max_length=250)
    footer_copyright_ar = models.CharField("Copyright (Arabic)", max_length=200)
    footer_copyright_en = models.CharField("Copyright (English)", max_length=200)
    footer_built_note_ar = models.CharField("Footer note (Arabic)", max_length=250)
    footer_built_note_en = models.CharField("Footer note (English)", max_length=250)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site Settings & Contact"
        verbose_name_plural = "Site Settings & Contact"

    def __str__(self) -> str:
        return f"Site Settings ({self.name_en})"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        pairs = [
            ("name_ar", "name_en", "site name"),
            ("tagline_ar", "tagline_en", "tagline"),
            ("hero_caption_ar", "hero_caption_en", "hero caption"),
            ("hero_banner_text_ar", "hero_banner_text_en", "hero banner text"),
            ("contact_heading_ar", "contact_heading_en", "contact heading"),
            ("contact_subtitle_ar", "contact_subtitle_en", "contact subtitle"),
            ("footer_copyright_ar", "footer_copyright_en", "footer copyright"),
        ]
        for ar_f, en_f, label in pairs:
            errors.update(
                validate_bilingual_pair(
                    getattr(self, ar_f),
                    getattr(self, en_f),
                    field_label=label,
                    ar_field=ar_f,
                    en_field=en_f,
                    required=True,
                )
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        for fname in ("logo_dark", "logo_light", "hero_bg", "hero_stamp", "hero_note_bg", "hero_book_cover"):
            strip_exif_from_image_field(getattr(self, fname))
        super().save(*args, **kwargs)


class SocialLink(TimestampedOrderedModel):
    """Social profile links managed inline on SiteSettings."""

    class Platform(models.TextChoices):
        X = "x", "X (Twitter)"
        INSTAGRAM = "instagram", "Instagram"
        LINKEDIN = "linkedin", "LinkedIn"

    site = models.ForeignKey(SiteSettings, on_delete=models.CASCADE, related_name="socials")
    platform = models.CharField("Platform", max_length=20, choices=Platform.choices)
    label_ar = models.CharField("Label (Arabic)", max_length=60)
    label_en = models.CharField("Label (English)", max_length=60)
    handle = models.CharField("Handle", max_length=100)
    url = models.URLField("Profile URL")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Social Link"
        verbose_name_plural = "Social Links"

    def __str__(self) -> str:
        return f"{self.get_platform_display()} ({self.handle})"


class HomeSettings(models.Model):
    """Singleton model for Home page section titles, intro block, and Glasgow background."""

    intro_title_ar = models.CharField("Intro heading (Arabic)", max_length=200)
    intro_title_en = models.CharField("Intro heading (English)", max_length=200)
    intro_body_ar = models.TextField("Intro body (Arabic)")
    intro_body_en = models.TextField("Intro body (English)")
    intro_cta_ar = models.CharField("Intro button text (Arabic)", max_length=100)
    intro_cta_en = models.CharField("Intro button text (English)", max_length=100)
    intro_portrait = models.ImageField("Intro portrait photo", upload_to="site/home/", validators=[validate_site_image])

    experience_title_ar = models.CharField("Experience title (Arabic)", max_length=150)
    experience_title_en = models.CharField("Experience title (English)", max_length=150)
    experience_subtitle_ar = models.CharField("Experience subtitle (Arabic)", max_length=300)
    experience_subtitle_en = models.CharField("Experience subtitle (English)", max_length=300)

    numbers_title_ar = models.CharField("Numbers title (Arabic)", max_length=150)
    numbers_title_en = models.CharField("Numbers title (English)", max_length=150)
    testimonials_title_ar = models.CharField("Testimonials title (Arabic)", max_length=150)
    testimonials_title_en = models.CharField("Testimonials title (English)", max_length=150)
    shalfa_title_ar = models.CharField("Shalfa section title (Arabic)", max_length=150)
    shalfa_title_en = models.CharField("Shalfa section title (English)", max_length=150)
    blog_title_ar = models.CharField("Blog section title (Arabic)", max_length=150)
    blog_title_en = models.CharField("Blog section title (English)", max_length=150)
    blog_view_all_ar = models.CharField("Blog view-all label (Arabic)", max_length=100)
    blog_view_all_en = models.CharField("Blog view-all label (English)", max_length=100)

    glasgow_title_ar = models.CharField("Glasgow title (Arabic)", max_length=150)
    glasgow_title_en = models.CharField("Glasgow title (English)", max_length=150)
    glasgow_subtitle_ar = models.CharField("Glasgow subtitle (Arabic)", max_length=200)
    glasgow_subtitle_en = models.CharField("Glasgow subtitle (English)", max_length=200)
    glasgow_bg = models.ImageField("Glasgow background photo", upload_to="site/glasgow/", validators=[validate_site_image])

    memories_title_ar = models.CharField("Memories title (Arabic)", max_length=150)
    memories_title_en = models.CharField("Memories title (English)", max_length=150)
    memories_subtitle_ar = models.CharField("Memories subtitle (Arabic)", max_length=200)
    memories_subtitle_en = models.CharField("Memories subtitle (English)", max_length=200)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Home Page Settings"
        verbose_name_plural = "Home Page Settings"

    def __str__(self) -> str:
        return "Home Page Settings"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("intro_title_ar", "intro_title_en", "intro title"),
            ("intro_body_ar", "intro_body_en", "intro body"),
            ("intro_cta_ar", "intro_cta_en", "intro CTA"),
            ("experience_title_ar", "experience_title_en", "experience title"),
            ("numbers_title_ar", "numbers_title_en", "numbers title"),
            ("testimonials_title_ar", "testimonials_title_en", "testimonials title"),
            ("shalfa_title_ar", "shalfa_title_en", "shalfa title"),
            ("blog_title_ar", "blog_title_en", "blog title"),
            ("glasgow_title_ar", "glasgow_title_en", "glasgow title"),
            ("memories_title_ar", "memories_title_en", "memories title"),
        ]:
            errors.update(
                validate_bilingual_pair(
                    getattr(self, ar_f),
                    getattr(self, en_f),
                    field_label=label,
                    ar_field=ar_f,
                    en_field=en_f,
                    required=True,
                )
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.intro_portrait)
        strip_exif_from_image_field(self.glasgow_bg)
        super().save(*args, **kwargs)


class Stat(TimestampedOrderedModel):
    """Impact in Numbers counter item."""

    class Color(models.TextChoices):
        PRIMARY = "primary", "Primary (#469291)"
        SECONDARY = "secondary", "Secondary (#e4181a)"
        NEUTRAL = "neutral", "Neutral"

    slug_key = models.SlugField("Identifier", max_length=50, unique=True)
    value = models.PositiveIntegerField("Numeric value")
    prefix = models.CharField("Prefix", max_length=20, blank=True)
    suffix = models.CharField("Suffix", max_length=20, blank=True)
    unit_ar = models.CharField("Unit (Arabic)", max_length=40, blank=True)
    unit_en = models.CharField("Unit (English)", max_length=40, blank=True)
    label_ar = models.CharField("Label (Arabic)", max_length=200)
    label_en = models.CharField("Label (English)", max_length=200)
    color = models.CharField("Accent color", max_length=20, choices=Color.choices, default=Color.PRIMARY)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Impact Stat"
        verbose_name_plural = "Impact Stats"

    def __str__(self) -> str:
        return f"{self.value}{self.suffix} — {self.label_en}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(
            validate_bilingual_pair(self.label_ar, self.label_en, field_label="label", ar_field="label_ar", en_field="label_en", required=True)
        )
        errors.update(
            validate_bilingual_pair(self.unit_ar, self.unit_en, field_label="unit", ar_field="unit_ar", en_field="unit_en", required=False)
        )
        if errors:
            raise ValidationError(errors)


class Testimonial(TimestampedOrderedModel):
    """Media leader testimonial item."""

    slug_key = models.SlugField("Identifier", max_length=50, unique=True)
    name_ar = models.CharField("Name (Arabic)", max_length=150)
    name_en = models.CharField("Name (English)", max_length=150)
    role_ar = models.CharField("Role / Title (Arabic)", max_length=150)
    role_en = models.CharField("Role / Title (English)", max_length=150)
    handle = models.CharField("X Handle", max_length=100)
    avatar = models.ImageField("Avatar photo", upload_to="site/testimonials/", validators=[validate_site_image])
    tweet_image = models.ImageField("Optional tweet screenshot", upload_to="site/testimonials/", blank=True, null=True, validators=[validate_site_image])
    tweet_quote_ar = models.TextField("Quote (Arabic)")
    tweet_quote_en = models.TextField("Quote (English)")
    tweet_url = models.URLField("Post URL on X")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Testimonial"
        verbose_name_plural = "Testimonials"

    def __str__(self) -> str:
        return f"{self.name_en} ({self.handle})"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("name_ar", "name_en", "name"),
            ("role_ar", "role_en", "role"),
            ("tweet_quote_ar", "tweet_quote_en", "quote"),
        ]:
            errors.update(
                validate_bilingual_pair(getattr(self, ar_f), getattr(self, en_f), field_label=label, ar_field=ar_f, en_field=en_f, required=True)
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.avatar)
        strip_exif_from_image_field(self.tweet_image)
        super().save(*args, **kwargs)


class GlasgowReel(TimestampedOrderedModel):
    """Glasgow vlog Instagram reel item."""

    code = models.CharField("Instagram reel code", max_length=60, unique=True)
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    thumbnail = models.ImageField("Cover thumbnail", upload_to="site/glasgow/", validators=[validate_site_image])
    url = models.URLField("Instagram reel URL")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Glasgow Reel"
        verbose_name_plural = "Glasgow Reels"

    def __str__(self) -> str:
        return f"{self.title_en} ({self.code})"

    def clean(self):
        super().clean()
        errors = validate_bilingual_pair(self.title_ar, self.title_en, field_label="title", ar_field="title_ar", en_field="title_en", required=True)
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.thumbnail)
        super().save(*args, **kwargs)


class MemoryFrame(TimestampedOrderedModel):
    """Memories in Frames orbiting gallery photo."""

    slug_key = models.SlugField("Identifier", max_length=50, unique=True)
    image = models.ImageField("Photo", upload_to="site/memories/", validators=[validate_site_image])
    alt_ar = models.CharField("Alt text (Arabic)", max_length=250)
    alt_en = models.CharField("Alt text (English)", max_length=250)
    caption_ar = models.CharField("Optional caption (Arabic)", max_length=250, blank=True)
    caption_en = models.CharField("Optional caption (English)", max_length=250, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Memory Frame"
        verbose_name_plural = "Memories Gallery"

    def __str__(self) -> str:
        return self.alt_en

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(validate_bilingual_pair(self.alt_ar, self.alt_en, field_label="alt text", ar_field="alt_ar", en_field="alt_en", required=True))
        errors.update(validate_bilingual_pair(self.caption_ar, self.caption_en, field_label="caption", ar_field="caption_ar", en_field="caption_en", required=False))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.image)
        super().save(*args, **kwargs)


class EntityLogo(TimestampedOrderedModel):
    """Partner/organization logo shared by About story parts and Experience pillars."""

    slug = models.SlugField("Slug", max_length=60, unique=True)
    name_ar = models.CharField("Name (Arabic)", max_length=120)
    name_en = models.CharField("Name (English)", max_length=120)
    logo = models.FileField("Logo file (PNG/WebP/SVG)", upload_to="site/logos/", validators=[validate_logo_or_svg_file])

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Entity Logo"
        verbose_name_plural = "Entity Logos"

    def __str__(self) -> str:
        return f"{self.name_en} / {self.name_ar}"

    def clean(self):
        super().clean()
        errors = validate_bilingual_pair(self.name_ar, self.name_en, field_label="name", ar_field="name_ar", en_field="name_en", required=True)
        if errors:
            raise ValidationError(errors)


class AboutPageSettings(models.Model):
    """Singleton model for About page intro, portrait, socials banner, and education block."""

    intro_title_ar = models.CharField("Intro title (Arabic)", max_length=200)
    intro_title_en = models.CharField("Intro title (English)", max_length=200)
    intro_body_ar = models.TextField("Intro body (Arabic)")
    intro_body_en = models.TextField("Intro body (English)")
    intro_cta_ar = models.CharField("Intro CTA (Arabic)", max_length=100)
    intro_cta_en = models.CharField("Intro CTA (English)", max_length=100)
    portrait = models.ImageField("Portrait photo", upload_to="site/about/", validators=[validate_site_image])

    socials_title_ar = models.CharField("Socials title (Arabic)", max_length=200)
    socials_title_en = models.CharField("Socials title (English)", max_length=200)
    socials_subtitle_ar = models.CharField("Socials subtitle (Arabic)", max_length=300)
    socials_subtitle_en = models.CharField("Socials subtitle (English)", max_length=300)

    education_title_ar = models.CharField("Education title (Arabic)", max_length=200)
    education_title_en = models.CharField("Education title (English)", max_length=200)
    education_degree_ar = models.CharField("Degree (Arabic)", max_length=250)
    education_degree_en = models.CharField("Degree (English)", max_length=250)
    education_logo = models.ImageField("University logo", upload_to="site/education/", validators=[validate_site_image])
    education_details_ar = models.TextField("Education details (Arabic, one paragraph per line)")
    education_details_en = models.TextField("Education details (English, one paragraph per line)")
    his_excellency_title_ar = models.CharField("Ceremonies title (Arabic)", max_length=200)
    his_excellency_title_en = models.CharField("Ceremonies title (English)", max_length=200)
    his_excellency_name_ar = models.CharField("University president name (Arabic)", max_length=200)
    his_excellency_name_en = models.CharField("University president name (English)", max_length=200)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "About Page Settings"
        verbose_name_plural = "About Page Settings"

    def __str__(self) -> str:
        return "About Page Settings"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("intro_title_ar", "intro_title_en", "intro title"),
            ("intro_body_ar", "intro_body_en", "intro body"),
            ("education_title_ar", "education_title_en", "education title"),
            ("education_degree_ar", "education_degree_en", "education degree"),
            ("education_details_ar", "education_details_en", "education details"),
        ]:
            errors.update(validate_bilingual_pair(getattr(self, ar_f), getattr(self, en_f), field_label=label, ar_field=ar_f, en_field=en_f, required=True))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.portrait)
        strip_exif_from_image_field(self.education_logo)
        super().save(*args, **kwargs)


class EducationPhoto(TimestampedOrderedModel):
    """Building or ceremony photo managed inline on AboutPageSettings."""

    class Category(models.TextChoices):
        BUILDING = "building", "Campus / Building Photo"
        CEREMONY = "ceremony", "Official Ceremony Photo"

    about = models.ForeignKey(AboutPageSettings, on_delete=models.CASCADE, related_name="education_photos")
    category = models.CharField("Category", max_length=20, choices=Category.choices, default=Category.CEREMONY)
    image = models.ImageField("Photo", upload_to="site/education/", validators=[validate_site_image])
    alt_ar = models.CharField("Alt text (Arabic)", max_length=250)
    alt_en = models.CharField("Alt text (English)", max_length=250)

    class Meta:
        ordering = ["category", "order", "id"]
        verbose_name = "Education Photo"
        verbose_name_plural = "Education Photos"

    def __str__(self) -> str:
        return f"{self.get_category_display()} — {self.alt_en}"

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.image)
        super().save(*args, **kwargs)


class StoryPart(TimestampedOrderedModel):
    """Career story section on the About page."""

    slug_key = models.SlugField("Identifier", max_length=60, unique=True)
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    text_ar = models.TextField("Story text (Arabic)")
    text_en = models.TextField("Story text (English)")
    logos = models.ManyToManyField(EntityLogo, blank=True, related_name="story_parts")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "About Story Part"
        verbose_name_plural = "About Story Parts"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(validate_bilingual_pair(self.title_ar, self.title_en, field_label="title", ar_field="title_ar", en_field="title_en", required=True))
        errors.update(validate_bilingual_pair(self.text_ar, self.text_en, field_label="text", ar_field="text_ar", en_field="text_en", required=True))
        if errors:
            raise ValidationError(errors)


class StoryPartImage(TimestampedOrderedModel):
    """Photo belonging to an About StoryPart."""

    story_part = models.ForeignKey(StoryPart, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("Photo", upload_to="site/about/story/", validators=[validate_site_image])
    alt_ar = models.CharField("Alt text (Arabic)", max_length=250)
    alt_en = models.CharField("Alt text (English)", max_length=250)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Story Image"
        verbose_name_plural = "Story Images"

    def __str__(self) -> str:
        return self.alt_en or self.alt_ar or f"Image #{self.pk}"

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.image)
        super().save(*args, **kwargs)


class WorkPageSettings(models.Model):
    """Singleton model for Work / Experience page header."""

    page_title_ar = models.CharField("Page title (Arabic)", max_length=200)
    page_title_en = models.CharField("Page title (English)", max_length=200)
    page_subtitle_ar = models.TextField("Page subtitle (Arabic)")
    page_subtitle_en = models.TextField("Page subtitle (English)")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Work Page Header"
        verbose_name_plural = "Work Page Header"

    def __str__(self) -> str:
        return "Work Page Header"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(validate_bilingual_pair(self.page_title_ar, self.page_title_en, field_label="page title", ar_field="page_title_ar", en_field="page_title_en", required=True))
        errors.update(validate_bilingual_pair(self.page_subtitle_ar, self.page_subtitle_en, field_label="page subtitle", ar_field="page_subtitle_ar", en_field="page_subtitle_en", required=True))
        if errors:
            raise ValidationError(errors)


class ExperiencePillar(TimestampedOrderedModel):
    """Three main experience pillars shown on Home & Work pages."""

    slug = models.SlugField("Slug", max_length=80, unique=True)
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    subtitle_ar = models.CharField("Subtitle (Arabic)", max_length=250)
    subtitle_en = models.CharField("Subtitle (English)", max_length=250)
    description_ar = models.TextField("Description (Arabic)")
    description_en = models.TextField("Description (English)")
    cover = models.ImageField("Cover photo", upload_to="site/work/pillars/", validators=[validate_site_image])
    route = models.CharField("Frontend route", max_length=120)
    highlights_ar = models.TextField("Highlights (Arabic, one per line)", blank=True)
    highlights_en = models.TextField("Highlights (English, one per line)", blank=True)
    entity_logos = models.ManyToManyField(EntityLogo, blank=True, related_name="pillars")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Experience Pillar"
        verbose_name_plural = "Experience Pillars"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("title_ar", "title_en", "title"),
            ("subtitle_ar", "subtitle_en", "subtitle"),
            ("description_ar", "description_en", "description"),
        ]:
            errors.update(validate_bilingual_pair(getattr(self, ar_f), getattr(self, en_f), field_label=label, ar_field=ar_f, en_field=en_f, required=True))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class CorporateSection(TimestampedOrderedModel):
    """Corporate Communications sub-sections (Leadership Projects, Digital Presence, Reports)."""

    slug = models.SlugField("Slug", max_length=80, unique=True)
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    summary_ar = models.TextField("Summary (Arabic)")
    summary_en = models.TextField("Summary (English)")
    cover = models.ImageField("Cover photo", upload_to="site/work/sections/", validators=[validate_site_image])
    has_units = models.BooleanField("Has child units", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Corporate Comms Section"
        verbose_name_plural = "Corporate Comms Sections"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(validate_bilingual_pair(self.title_ar, self.title_en, field_label="title", ar_field="title_ar", en_field="title_en", required=True))
        errors.update(validate_bilingual_pair(self.summary_ar, self.summary_en, field_label="summary", ar_field="summary_ar", en_field="summary_en", required=True))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class ProjectUnit(TimestampedOrderedModel):
    """Individual project or unit inside a CorporateSection (e.g. Budget, Protocol, Reports)."""

    section = models.ForeignKey(CorporateSection, on_delete=models.CASCADE, related_name="units")
    slug = models.SlugField("Slug", max_length=80, unique=True)
    is_direct_project = models.BooleanField(
        "Direct section project",
        default=False,
        help_text="Check when this section opens directly into the project detail view (e.g. Reports).",
    )
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    summary_ar = models.TextField("Summary (Arabic)")
    summary_en = models.TextField("Summary (English)")
    paragraphs_ar = models.TextField("Story paragraphs (Arabic, one paragraph per line)")
    paragraphs_en = models.TextField("Story paragraphs (English, one paragraph per line)")
    cover = models.ImageField("Cover photo", upload_to="site/work/projects/", validators=[validate_site_image])

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Work Project / Unit"
        verbose_name_plural = "Work Projects & Units"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("title_ar", "title_en", "title"),
            ("summary_ar", "summary_en", "summary"),
            ("paragraphs_ar", "paragraphs_en", "paragraphs"),
        ]:
            errors.update(validate_bilingual_pair(getattr(self, ar_f), getattr(self, en_f), field_label=label, ar_field=ar_f, en_field=en_f, required=True))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class ProjectGalleryItem(TimestampedOrderedModel):
    """Image or Tweet card in a ProjectUnit's gallery."""

    class ItemType(models.TextChoices):
        IMAGE = "image", "Image"
        TWEET = "tweet", "Tweet Card"

    project = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name="gallery")
    item_type = models.CharField("Type", max_length=16, choices=ItemType.choices, default=ItemType.IMAGE)
    image = models.ImageField("Photo", upload_to="site/work/gallery/", validators=[validate_site_image])
    spine = models.ImageField(
        "Spine image",
        upload_to="site/work/spines/",
        blank=True,
        null=True,
        validators=[validate_site_image],
        help_text="Optional book spine image shown on the bookshelf (for Reports & Research and Digital Content Series).",
    )
    alt_ar = models.CharField("Alt text (Arabic)", max_length=250)
    alt_en = models.CharField("Alt text (English)", max_length=250)
    caption_ar = models.CharField("Caption (Arabic)", max_length=350, blank=True)
    caption_en = models.CharField("Caption (English)", max_length=350, blank=True)
    url = models.URLField("Optional Tweet / External URL", blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Project Gallery Item"
        verbose_name_plural = "Project Gallery Items"

    def __str__(self) -> str:
        return self.caption_en or self.alt_en or f"Gallery #{self.pk}"

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.image)
        strip_exif_from_image_field(self.spine)
        super().save(*args, **kwargs)


class MediaProductionCard(TimestampedOrderedModel):
    """Cards shown on the Media Production page."""

    slug = models.SlugField("Slug", max_length=80, unique=True)
    title_ar = models.CharField("Title (Arabic)", max_length=200)
    title_en = models.CharField("Title (English)", max_length=200)
    description_ar = models.TextField("Description (Arabic)")
    description_en = models.TextField("Description (English)")
    cover = models.ImageField("Cover photo", upload_to="site/work/media/", validators=[validate_site_image])
    route = models.CharField("Frontend route", max_length=120, blank=True)
    card_only = models.BooleanField("Card only (no link)", default=False)
    badge_ar = models.CharField("Optional badge (Arabic)", max_length=60, blank=True)
    badge_en = models.CharField("Optional badge (English)", max_length=60, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Media Production Card"
        verbose_name_plural = "Media Production Cards"

    def __str__(self) -> str:
        return f"{self.title_en} / {self.title_ar}"

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        for ar_f, en_f, label in [
            ("title_ar", "title_en", "title"),
            ("description_ar", "description_en", "description"),
        ]:
            errors.update(validate_bilingual_pair(getattr(self, ar_f), getattr(self, en_f), field_label=label, ar_field=ar_f, en_field=en_f, required=True))
        errors.update(validate_bilingual_pair(self.badge_ar, self.badge_en, field_label="badge", ar_field="badge_ar", en_field="badge_en", required=False))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.cover)
        super().save(*args, **kwargs)


class MediaEventPhoto(TimestampedOrderedModel):
    """Photos displayed on the Media Events gallery page."""

    slug_key = models.SlugField("Identifier", max_length=50, unique=True)
    image = models.ImageField("Event photo", upload_to="site/work/events/", validators=[validate_site_image])
    alt_ar = models.CharField("Alt text (Arabic)", max_length=250)
    alt_en = models.CharField("Alt text (English)", max_length=250)
    caption_ar = models.CharField("Optional caption (Arabic)", max_length=250, blank=True)
    caption_en = models.CharField("Optional caption (English)", max_length=250, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Media Event Photo"
        verbose_name_plural = "Media Events Gallery"

    def __str__(self) -> str:
        return self.alt_en

    def clean(self):
        super().clean()
        errors: dict[str, str] = {}
        errors.update(validate_bilingual_pair(self.alt_ar, self.alt_en, field_label="alt text", ar_field="alt_ar", en_field="alt_en", required=True))
        errors.update(validate_bilingual_pair(self.caption_ar, self.caption_en, field_label="caption", ar_field="caption_ar", en_field="caption_en", required=False))
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        strip_exif_from_image_field(self.image)
        super().save(*args, **kwargs)
