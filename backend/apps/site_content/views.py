"""Public read-only API views for Site Settings, Home, About, and Work sections."""

from django.http import Http404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    AboutPageSettings,
    CorporateSection,
    ExperiencePillar,
    GlasgowReel,
    HomeSettings,
    MediaEventPhoto,
    MediaProductionCard,
    MemoryFrame,
    SiteSettings,
    Stat,
    StoryPart,
    Testimonial,
    WorkPageSettings,
)
from .serializers import (
    AboutPageSettingsSerializer,
    CorporateSectionSerializer,
    ExperiencePillarSerializer,
    GlasgowReelSerializer,
    HomeSettingsSerializer,
    MediaEventPhotoSerializer,
    MediaProductionCardSerializer,
    MemoryFrameSerializer,
    SiteSettingsSerializer,
    StatSerializer,
    StoryPartSerializer,
    TestimonialSerializer,
)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class SiteConfigAPIView(APIView):
    def get(self, request):
        site = SiteSettings.objects.prefetch_related("socials").first()
        if not site:
            raise Http404("Site settings not initialized.")
        return Response(SiteSettingsSerializer(site, context={"request": request}).data)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class HomeContentAPIView(APIView):
    def get(self, request):
        home = HomeSettings.objects.first()
        if not home:
            raise Http404("Home settings not initialized.")
        ctx = {"request": request}
        data = HomeSettingsSerializer(home, context=ctx).data
        data["stats"] = StatSerializer(Stat.objects.filter(is_published=True).order_by("order", "id"), many=True, context=ctx).data
        data["testimonials"] = TestimonialSerializer(Testimonial.objects.filter(is_published=True).order_by("order", "id"), many=True, context=ctx).data
        data["glasgow_reels"] = GlasgowReelSerializer(GlasgowReel.objects.filter(is_published=True).order_by("order", "id"), many=True, context=ctx).data
        data["memories"] = MemoryFrameSerializer(MemoryFrame.objects.filter(is_published=True).order_by("order", "id"), many=True, context=ctx).data
        return Response(data)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class AboutContentAPIView(APIView):
    def get(self, request):
        about = AboutPageSettings.objects.prefetch_related("education_photos").first()
        if not about:
            raise Http404("About settings not initialized.")
        ctx = {"request": request}
        data = AboutPageSettingsSerializer(about, context=ctx).data
        story_qs = StoryPart.objects.filter(is_published=True).prefetch_related("logos", "images").order_by("order", "id")
        data["story_parts"] = StoryPartSerializer(story_qs, many=True, context=ctx).data
        return Response(data)


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class WorkContentAPIView(APIView):
    def get(self, request):
        work_header = WorkPageSettings.objects.first()
        if not work_header:
            raise Http404("Work page header not initialized.")
        ctx = {"request": request}
        pillars = ExperiencePillar.objects.filter(is_published=True).prefetch_related("entity_logos").order_by("order", "id")
        sections = CorporateSection.objects.filter(is_published=True).prefetch_related("units__gallery").order_by("order", "id")
        media_cards = MediaProductionCard.objects.filter(is_published=True).order_by("order", "id")
        event_photos = MediaEventPhoto.objects.filter(is_published=True).order_by("order", "id")
        return Response({
            "page_title_ar": work_header.page_title_ar,
            "page_title_en": work_header.page_title_en,
            "page_subtitle_ar": work_header.page_subtitle_ar,
            "page_subtitle_en": work_header.page_subtitle_en,
            "pillars": ExperiencePillarSerializer(pillars, many=True, context=ctx).data,
            "corporate_sections": CorporateSectionSerializer(sections, many=True, context=ctx).data,
            "media_production_cards": MediaProductionCardSerializer(media_cards, many=True, context=ctx).data,
            "media_event_photos": MediaEventPhotoSerializer(event_photos, many=True, context=ctx).data,
        })
