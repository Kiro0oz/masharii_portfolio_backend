"""Admin classes for Site Settings, Home, About, and Work sections."""

from adminsortable2.admin import SortableAdminBase, SortableAdminMixin, SortableStackedInline
from django import forms
from django.contrib import admin
from django.utils.html import format_html

from apps.content.admin import make_published, make_unpublished, render_thumbnail
from apps.content.forms import (
    LTR_TEXT_ATTRS,
    LTR_TEXTAREA_ATTRS,
    RTL_TEXT_ATTRS,
    RTL_TEXTAREA_ATTRS,
)

from .models import (
    AboutPageSettings,
    CorporateSection,
    EducationPhoto,
    EntityLogo,
    ExperiencePillar,
    GlasgowReel,
    HomeSettings,
    MediaEventPhoto,
    MediaProductionCard,
    MemoryFrame,
    ProjectGalleryItem,
    ProjectUnit,
    SiteSettings,
    SocialLink,
    Stat,
    StoryPart,
    StoryPartImage,
    Testimonial,
    WorkPageSettings,
)


def apply_bilingual_widgets(form_cls):
    """Automatically apply RTL/LTR attributes to *_ar and *_en fields on a ModelForm."""
    for name, field in form_cls.base_fields.items():
        if name.endswith("_ar"):
            attrs = RTL_TEXTAREA_ATTRS if isinstance(field.widget, forms.Textarea) else RTL_TEXT_ATTRS
            field.widget.attrs.update(attrs)
        elif name.endswith("_en"):
            attrs = LTR_TEXTAREA_ATTRS if isinstance(field.widget, forms.Textarea) else LTR_TEXT_ATTRS
            field.widget.attrs.update(attrs)
    return form_cls


class BilingualModelAdmin(SortableAdminBase, admin.ModelAdmin):
    def get_form(self, request, obj=None, **kwargs):
        form_cls = super().get_form(request, obj, **kwargs)
        return apply_bilingual_widgets(form_cls)


class SingletonAdminMixin:
    def has_add_permission(self, request):
        if self.model.objects.exists():
            return False
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


class SocialLinkInline(SortableStackedInline):
    model = SocialLink
    extra = 0
    fields = (("platform", "handle"), ("label_ar", "label_en"), ("url", "is_published"))


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonAdminMixin, BilingualModelAdmin):
    inlines = [SocialLinkInline]
    list_display = ("name_en", "name_ar", "contact_email", "whatsapp_number", "updated_at")
    fieldsets = (
        (
            "Brand & Hero — Arabic (العربية)",
            {
                "fields": ("name_ar", "tagline_ar", "hero_caption_ar", "hero_banner_text_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
            },
        ),
        (
            "Brand & Hero — English",
            {
                "fields": ("name_en", "tagline_en", "hero_caption_en", "hero_banner_text_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
            },
        ),
        (
            "Brand & Hero Images",
            {
                "fields": ("logo_dark", "logo_light", "hero_bg", "hero_stamp", "hero_note_bg", "hero_book_cover"),
            },
        ),
        (
            "Navigation Labels (Arabic / English)",
            {
                "fields": (
                    ("nav_home_ar", "nav_home_en"),
                    ("nav_about_ar", "nav_about_en"),
                    ("nav_work_ar", "nav_work_en"),
                    ("nav_podcasts_ar", "nav_podcasts_en"),
                    ("nav_blog_ar", "nav_blog_en"),
                    ("nav_contact_ar", "nav_contact_en"),
                ),
            },
        ),
        (
            "Contact & Footer",
            {
                "fields": (
                    "contact_email",
                    "whatsapp_number",
                    "whatsapp_url",
                    ("contact_heading_ar", "contact_heading_en"),
                    ("contact_subtitle_ar", "contact_subtitle_en"),
                    ("email_label_ar", "email_label_en"),
                    ("whatsapp_label_ar", "whatsapp_label_en"),
                    ("form_title_ar", "form_title_en"),
                    ("name_label_ar", "name_label_en"),
                    ("phone_label_ar", "phone_label_en"),
                    ("subject_label_ar", "subject_label_en"),
                    ("message_label_ar", "message_label_en"),
                    ("submit_label_ar", "submit_label_en"),
                    ("draft_notice_ar", "draft_notice_en"),
                    ("footer_copyright_ar", "footer_copyright_en"),
                    ("footer_built_note_ar", "footer_built_note_en"),
                ),
            },
        ),
    )


@admin.register(HomeSettings)
class HomeSettingsAdmin(SingletonAdminMixin, BilingualModelAdmin):
    list_display = ("intro_title_en", "intro_title_ar", "updated_at")
    fieldsets = (
        (
            "Intro Section — Arabic (العربية)",
            {
                "fields": ("intro_title_ar", "intro_body_ar", "intro_cta_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
            },
        ),
        (
            "Intro Section — English",
            {
                "fields": ("intro_title_en", "intro_body_en", "intro_cta_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
            },
        ),
        (
            "Home Section Images",
            {
                "fields": ("intro_portrait", "glasgow_bg"),
            },
        ),
        (
            "Section Headings (Arabic / English)",
            {
                "fields": (
                    ("experience_title_ar", "experience_title_en"),
                    ("experience_subtitle_ar", "experience_subtitle_en"),
                    ("numbers_title_ar", "numbers_title_en"),
                    ("testimonials_title_ar", "testimonials_title_en"),
                    ("shalfa_title_ar", "shalfa_title_en"),
                    ("blog_title_ar", "blog_title_en"),
                    ("blog_view_all_ar", "blog_view_all_en"),
                    ("glasgow_title_ar", "glasgow_title_en"),
                    ("glasgow_subtitle_ar", "glasgow_subtitle_en"),
                    ("memories_title_ar", "memories_title_en"),
                    ("memories_subtitle_ar", "memories_subtitle_en"),
                ),
            },
        ),
    )


@admin.register(Stat)
class StatAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("value", "suffix", "label_en", "label_ar", "color", "is_published", "order")
    list_editable = ("is_published",)
    list_filter = ("color", "is_published")
    actions = [make_published, make_unpublished]


@admin.register(Testimonial)
class TestimonialAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "name_en", "name_ar", "handle", "is_published", "order")
    list_display_links = ("thumb", "name_en", "name_ar")
    list_editable = ("is_published",)
    search_fields = ("name_ar", "name_en", "handle", "tweet_quote_ar", "tweet_quote_en")
    actions = [make_published, make_unpublished]

    @admin.display(description="Avatar")
    def thumb(self, obj):
        return render_thumbnail(obj.avatar, obj.name_en)


@admin.register(GlasgowReel)
class GlasgowReelAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "title_en", "title_ar", "code", "is_published", "order")
    list_display_links = ("thumb", "title_en", "title_ar")
    list_editable = ("is_published",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Cover")
    def thumb(self, obj):
        return render_thumbnail(obj.thumbnail, obj.title_en)


@admin.register(MemoryFrame)
class MemoryFrameAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "alt_en", "alt_ar", "is_published", "order")
    list_display_links = ("thumb", "alt_en", "alt_ar")
    list_editable = ("is_published",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Photo")
    def thumb(self, obj):
        return render_thumbnail(obj.image, obj.alt_en)


@admin.register(EntityLogo)
class EntityLogoAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "name_en", "name_ar", "slug", "is_published", "order")
    list_display_links = ("thumb", "name_en", "name_ar")
    list_editable = ("is_published",)

    @admin.display(description="Logo")
    def thumb(self, obj):
        if not obj.logo:
            return "—"
        return format_html('<img src="{}" alt="{}" class="admin-thumb" />', obj.logo.url, obj.name_en)


class EducationPhotoInline(SortableStackedInline):
    model = EducationPhoto
    extra = 0
    readonly_fields = ("preview",)
    fields = (("category", "image", "preview"), ("alt_ar", "alt_en"), "is_published")

    @admin.display(description="Preview")
    def preview(self, obj):
        return render_thumbnail(obj.image, obj.alt_en or "Education photo")


@admin.register(AboutPageSettings)
class AboutPageSettingsAdmin(SingletonAdminMixin, BilingualModelAdmin):
    inlines = [EducationPhotoInline]
    list_display = ("intro_title_en", "intro_title_ar", "updated_at")
    fieldsets = (
        (
            "About Intro — Arabic (العربية)",
            {
                "fields": ("intro_title_ar", "intro_body_ar", "intro_cta_ar", "socials_title_ar", "socials_subtitle_ar"),
                "classes": ("bilingual-fieldset", "bilingual-arabic"),
            },
        ),
        (
            "About Intro — English",
            {
                "fields": ("intro_title_en", "intro_body_en", "intro_cta_en", "socials_title_en", "socials_subtitle_en"),
                "classes": ("bilingual-fieldset", "bilingual-english"),
            },
        ),
        (
            "Portrait & University Logo",
            {
                "fields": ("portrait", "education_logo"),
            },
        ),
        (
            "Education — Arabic & English",
            {
                "fields": (
                    ("education_title_ar", "education_title_en"),
                    ("education_degree_ar", "education_degree_en"),
                    ("his_excellency_title_ar", "his_excellency_title_en"),
                    ("his_excellency_name_ar", "his_excellency_name_en"),
                    "education_details_ar",
                    "education_details_en",
                ),
            },
        ),
    )


class StoryPartImageInline(SortableStackedInline):
    model = StoryPartImage
    extra = 0
    readonly_fields = ("preview",)
    fields = (("image", "preview"), ("alt_ar", "alt_en"), "is_published")

    @admin.display(description="Preview")
    def preview(self, obj):
        return render_thumbnail(obj.image, obj.alt_en or "Story image")


@admin.register(StoryPart)
class StoryPartAdmin(SortableAdminMixin, BilingualModelAdmin):
    inlines = [StoryPartImageInline]
    list_display = ("title_en", "title_ar", "slug_key", "is_published", "order")
    list_editable = ("is_published",)
    filter_horizontal = ("logos",)
    actions = [make_published, make_unpublished]


@admin.register(WorkPageSettings)
class WorkPageSettingsAdmin(SingletonAdminMixin, BilingualModelAdmin):
    list_display = ("page_title_en", "page_title_ar", "updated_at")


@admin.register(ExperiencePillar)
class ExperiencePillarAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "title_en", "title_ar", "route", "is_published", "order")
    list_display_links = ("thumb", "title_en", "title_ar")
    list_editable = ("is_published",)
    filter_horizontal = ("entity_logos",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Cover")
    def thumb(self, obj):
        return render_thumbnail(obj.cover, obj.title_en)


@admin.register(CorporateSection)
class CorporateSectionAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "title_en", "title_ar", "has_units", "is_published", "order")
    list_display_links = ("thumb", "title_en", "title_ar")
    list_editable = ("is_published",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Cover")
    def thumb(self, obj):
        return render_thumbnail(obj.cover, obj.title_en)


class ProjectGalleryItemInline(SortableStackedInline):
    model = ProjectGalleryItem
    extra = 0
    readonly_fields = ("preview", "spine_preview")
    fields = (
        ("item_type", "url"),
        ("image", "preview"),
        ("spine", "spine_preview"),
        ("alt_ar", "alt_en"),
        ("caption_ar", "caption_en"),
        "is_published",
    )

    @admin.display(description="Photo preview")
    def preview(self, obj):
        return render_thumbnail(obj.image, obj.alt_en or "Gallery item")

    @admin.display(description="Spine preview")
    def spine_preview(self, obj):
        return render_thumbnail(obj.spine, obj.caption_en or obj.alt_en or "Book spine")


@admin.register(ProjectUnit)
class ProjectUnitAdmin(SortableAdminMixin, BilingualModelAdmin):
    inlines = [ProjectGalleryItemInline]
    list_display = ("thumb", "title_en", "title_ar", "section", "is_direct_project", "is_published", "order")
    list_display_links = ("thumb", "title_en", "title_ar")
    list_editable = ("is_published",)
    list_filter = ("section", "is_direct_project", "is_published")
    actions = [make_published, make_unpublished]

    @admin.display(description="Cover")
    def thumb(self, obj):
        return render_thumbnail(obj.cover, obj.title_en)


@admin.register(MediaProductionCard)
class MediaProductionCardAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "title_en", "title_ar", "route", "card_only", "is_published", "order")
    list_display_links = ("thumb", "title_en", "title_ar")
    list_editable = ("is_published",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Cover")
    def thumb(self, obj):
        return render_thumbnail(obj.cover, obj.title_en)


@admin.register(MediaEventPhoto)
class MediaEventPhotoAdmin(SortableAdminMixin, BilingualModelAdmin):
    list_display = ("thumb", "alt_en", "alt_ar", "is_published", "order")
    list_display_links = ("thumb", "alt_en", "alt_ar")
    list_editable = ("is_published",)
    actions = [make_published, make_unpublished]

    @admin.display(description="Photo")
    def thumb(self, obj):
        return render_thumbnail(obj.image, obj.alt_en)
