"""DRF serializers for Site Settings, Home, About, and Work endpoints."""

from rest_framework import serializers

from apps.content.serializers import absolute_file_url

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


def split_lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


class SocialLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SocialLink
        fields = ["platform", "label_ar", "label_en", "handle", "url", "order"]


class SiteSettingsSerializer(serializers.ModelSerializer):
    logo_dark = serializers.SerializerMethodField()
    logo_light = serializers.SerializerMethodField()
    hero_bg = serializers.SerializerMethodField()
    hero_stamp = serializers.SerializerMethodField()
    hero_note_bg = serializers.SerializerMethodField()
    hero_book_cover = serializers.SerializerMethodField()
    socials = serializers.SerializerMethodField()

    class Meta:
        model = SiteSettings
        fields = [
            "name_ar", "name_en",
            "tagline_ar", "tagline_en",
            "hero_caption_ar", "hero_caption_en",
            "hero_banner_text_ar", "hero_banner_text_en",
            "logo_dark", "logo_light", "hero_bg", "hero_stamp", "hero_note_bg", "hero_book_cover",
            "nav_home_ar", "nav_home_en",
            "nav_about_ar", "nav_about_en",
            "nav_work_ar", "nav_work_en",
            "nav_podcasts_ar", "nav_podcasts_en",
            "nav_blog_ar", "nav_blog_en",
            "nav_contact_ar", "nav_contact_en",
            "contact_heading_ar", "contact_heading_en",
            "contact_subtitle_ar", "contact_subtitle_en",
            "contact_email", "whatsapp_number", "whatsapp_url",
            "email_label_ar", "email_label_en",
            "whatsapp_label_ar", "whatsapp_label_en",
            "form_title_ar", "form_title_en",
            "name_label_ar", "name_label_en",
            "phone_label_ar", "phone_label_en",
            "subject_label_ar", "subject_label_en",
            "message_label_ar", "message_label_en",
            "submit_label_ar", "submit_label_en",
            "draft_notice_ar", "draft_notice_en",
            "footer_copyright_ar", "footer_copyright_en",
            "footer_built_note_ar", "footer_built_note_en",
            "socials",
        ]

    def get_logo_dark(self, obj): return absolute_file_url(self.context.get("request"), obj.logo_dark)
    def get_logo_light(self, obj): return absolute_file_url(self.context.get("request"), obj.logo_light)
    def get_hero_bg(self, obj): return absolute_file_url(self.context.get("request"), obj.hero_bg)
    def get_hero_stamp(self, obj): return absolute_file_url(self.context.get("request"), obj.hero_stamp)
    def get_hero_note_bg(self, obj): return absolute_file_url(self.context.get("request"), obj.hero_note_bg)
    def get_hero_book_cover(self, obj): return absolute_file_url(self.context.get("request"), obj.hero_book_cover)

    def get_socials(self, obj):
        qs = obj.socials.filter(is_published=True).order_by("order", "id")
        return SocialLinkSerializer(qs, many=True).data


class StatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stat
        fields = ["slug_key", "value", "prefix", "suffix", "unit_ar", "unit_en", "label_ar", "label_en", "color", "order"]


class TestimonialSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()
    tweet_image = serializers.SerializerMethodField()

    class Meta:
        model = Testimonial
        fields = [
            "slug_key", "name_ar", "name_en", "role_ar", "role_en",
            "handle", "avatar", "tweet_image", "tweet_quote_ar", "tweet_quote_en", "tweet_url", "order",
        ]

    def get_avatar(self, obj): return absolute_file_url(self.context.get("request"), obj.avatar)
    def get_tweet_image(self, obj): return absolute_file_url(self.context.get("request"), obj.tweet_image)


class GlasgowReelSerializer(serializers.ModelSerializer):
    thumbnail = serializers.SerializerMethodField()

    class Meta:
        model = GlasgowReel
        fields = ["id", "code", "title_ar", "title_en", "thumbnail", "url", "order"]

    def get_thumbnail(self, obj): return absolute_file_url(self.context.get("request"), obj.thumbnail)


class MemoryFrameSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()

    class Meta:
        model = MemoryFrame
        fields = ["slug_key", "src", "alt_ar", "alt_en", "caption_ar", "caption_en", "order"]

    def get_src(self, obj): return absolute_file_url(self.context.get("request"), obj.image)


class HomeSettingsSerializer(serializers.ModelSerializer):
    intro_portrait = serializers.SerializerMethodField()
    glasgow_bg = serializers.SerializerMethodField()

    class Meta:
        model = HomeSettings
        fields = [
            "intro_title_ar", "intro_title_en",
            "intro_body_ar", "intro_body_en",
            "intro_cta_ar", "intro_cta_en",
            "intro_portrait",
            "experience_title_ar", "experience_title_en",
            "experience_subtitle_ar", "experience_subtitle_en",
            "numbers_title_ar", "numbers_title_en",
            "testimonials_title_ar", "testimonials_title_en",
            "shalfa_title_ar", "shalfa_title_en",
            "blog_title_ar", "blog_title_en",
            "blog_view_all_ar", "blog_view_all_en",
            "glasgow_title_ar", "glasgow_title_en",
            "glasgow_subtitle_ar", "glasgow_subtitle_en",
            "glasgow_bg",
            "memories_title_ar", "memories_title_en",
            "memories_subtitle_ar", "memories_subtitle_en",
        ]

    def get_intro_portrait(self, obj): return absolute_file_url(self.context.get("request"), obj.intro_portrait)
    def get_glasgow_bg(self, obj): return absolute_file_url(self.context.get("request"), obj.glasgow_bg)


class EntityLogoSerializer(serializers.ModelSerializer):
    logo = serializers.SerializerMethodField()

    class Meta:
        model = EntityLogo
        fields = ["slug", "name_ar", "name_en", "logo"]

    def get_logo(self, obj): return absolute_file_url(self.context.get("request"), obj.logo)


class StoryPartImageSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()

    class Meta:
        model = StoryPartImage
        fields = ["src", "alt_ar", "alt_en", "order"]

    def get_src(self, obj): return absolute_file_url(self.context.get("request"), obj.image)


class StoryPartSerializer(serializers.ModelSerializer):
    logos = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()

    class Meta:
        model = StoryPart
        fields = ["slug_key", "title_ar", "title_en", "text_ar", "text_en", "logos", "images", "order"]

    def get_logos(self, obj):
        qs = obj.logos.filter(is_published=True).order_by("order", "id")
        return EntityLogoSerializer(qs, many=True, context=self.context).data

    def get_images(self, obj):
        qs = obj.images.filter(is_published=True).order_by("order", "id")
        return StoryPartImageSerializer(qs, many=True, context=self.context).data


class EducationPhotoSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()

    class Meta:
        model = EducationPhoto
        fields = ["category", "src", "alt_ar", "alt_en", "order"]

    def get_src(self, obj): return absolute_file_url(self.context.get("request"), obj.image)


class AboutPageSettingsSerializer(serializers.ModelSerializer):
    portrait = serializers.SerializerMethodField()
    education_logo = serializers.SerializerMethodField()
    education_details_ar_list = serializers.SerializerMethodField()
    education_details_en_list = serializers.SerializerMethodField()
    building_photos = serializers.SerializerMethodField()
    ceremony_photos = serializers.SerializerMethodField()

    class Meta:
        model = AboutPageSettings
        fields = [
            "intro_title_ar", "intro_title_en",
            "intro_body_ar", "intro_body_en",
            "intro_cta_ar", "intro_cta_en",
            "portrait",
            "socials_title_ar", "socials_title_en",
            "socials_subtitle_ar", "socials_subtitle_en",
            "education_title_ar", "education_title_en",
            "education_degree_ar", "education_degree_en",
            "education_logo",
            "education_details_ar_list", "education_details_en_list",
            "his_excellency_title_ar", "his_excellency_title_en",
            "his_excellency_name_ar", "his_excellency_name_en",
            "building_photos", "ceremony_photos",
        ]

    def get_portrait(self, obj): return absolute_file_url(self.context.get("request"), obj.portrait)
    def get_education_logo(self, obj): return absolute_file_url(self.context.get("request"), obj.education_logo)
    def get_education_details_ar_list(self, obj): return split_lines(obj.education_details_ar)
    def get_education_details_en_list(self, obj): return split_lines(obj.education_details_en)

    def get_building_photos(self, obj):
        qs = obj.education_photos.filter(is_published=True, category=EducationPhoto.Category.BUILDING).order_by("order", "id")
        return EducationPhotoSerializer(qs, many=True, context=self.context).data

    def get_ceremony_photos(self, obj):
        qs = obj.education_photos.filter(is_published=True, category=EducationPhoto.Category.CEREMONY).order_by("order", "id")
        return EducationPhotoSerializer(qs, many=True, context=self.context).data


class ExperiencePillarSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()
    highlights_ar_list = serializers.SerializerMethodField()
    highlights_en_list = serializers.SerializerMethodField()
    entity_logos = serializers.SerializerMethodField()

    class Meta:
        model = ExperiencePillar
        fields = [
            "slug", "order",
            "title_ar", "title_en",
            "subtitle_ar", "subtitle_en",
            "description_ar", "description_en",
            "cover", "route",
            "highlights_ar_list", "highlights_en_list",
            "entity_logos",
        ]

    def get_cover(self, obj): return absolute_file_url(self.context.get("request"), obj.cover)
    def get_highlights_ar_list(self, obj): return split_lines(obj.highlights_ar)
    def get_highlights_en_list(self, obj): return split_lines(obj.highlights_en)

    def get_entity_logos(self, obj):
        qs = obj.entity_logos.filter(is_published=True).order_by("order", "id")
        return EntityLogoSerializer(qs, many=True, context=self.context).data


class ProjectGalleryItemSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()
    spine = serializers.SerializerMethodField()

    class Meta:
        model = ProjectGalleryItem
        fields = ["item_type", "src", "spine", "alt_ar", "alt_en", "caption_ar", "caption_en", "url", "order"]

    def get_src(self, obj): return absolute_file_url(self.context.get("request"), obj.image)
    def get_spine(self, obj): return absolute_file_url(self.context.get("request"), obj.spine)


class ProjectUnitSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()
    paragraphs_ar_list = serializers.SerializerMethodField()
    paragraphs_en_list = serializers.SerializerMethodField()
    gallery = serializers.SerializerMethodField()
    parent = serializers.CharField(source="section.slug", read_only=True)

    class Meta:
        model = ProjectUnit
        fields = [
            "slug", "parent", "is_direct_project", "order",
            "title_ar", "title_en",
            "summary_ar", "summary_en",
            "paragraphs_ar_list", "paragraphs_en_list",
            "cover", "gallery",
        ]

    def get_cover(self, obj): return absolute_file_url(self.context.get("request"), obj.cover)
    def get_paragraphs_ar_list(self, obj): return split_lines(obj.paragraphs_ar)
    def get_paragraphs_en_list(self, obj): return split_lines(obj.paragraphs_en)

    def get_gallery(self, obj):
        qs = obj.gallery.filter(is_published=True).order_by("order", "id")
        return ProjectGalleryItemSerializer(qs, many=True, context=self.context).data


class CorporateSectionSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()
    units = serializers.SerializerMethodField()
    direct_project = serializers.SerializerMethodField()

    class Meta:
        model = CorporateSection
        fields = [
            "slug", "order",
            "title_ar", "title_en",
            "summary_ar", "summary_en",
            "cover", "has_units",
            "units", "direct_project",
        ]

    def get_cover(self, obj): return absolute_file_url(self.context.get("request"), obj.cover)

    def get_units(self, obj):
        qs = obj.units.filter(is_published=True, is_direct_project=False).order_by("order", "id")
        return ProjectUnitSerializer(qs, many=True, context=self.context).data

    def get_direct_project(self, obj):
        direct = obj.units.filter(is_published=True, is_direct_project=True).order_by("order", "id").first()
        if not direct:
            return None
        return ProjectUnitSerializer(direct, context=self.context).data


class MediaProductionCardSerializer(serializers.ModelSerializer):
    cover = serializers.SerializerMethodField()

    class Meta:
        model = MediaProductionCard
        fields = [
            "slug", "order",
            "title_ar", "title_en",
            "description_ar", "description_en",
            "cover", "route", "card_only",
            "badge_ar", "badge_en",
        ]

    def get_cover(self, obj): return absolute_file_url(self.context.get("request"), obj.cover)


class MediaEventPhotoSerializer(serializers.ModelSerializer):
    src = serializers.SerializerMethodField()

    class Meta:
        model = MediaEventPhoto
        fields = ["slug_key", "src", "alt_ar", "alt_en", "caption_ar", "caption_en", "order"]

    def get_src(self, obj): return absolute_file_url(self.context.get("request"), obj.image)
