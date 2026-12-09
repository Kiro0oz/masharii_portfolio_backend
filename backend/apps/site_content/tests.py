"""Tests for Phase 2 site_content models, API endpoints, and admin pages."""

import tempfile

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from apps.content.tests import make_test_image
from apps.site_content.models import (
    AboutPageSettings,
    CorporateSection,
    ExperiencePillar,
    GlasgowReel,
    HomeSettings,
    MediaEventPhoto,
    MediaProductionCard,
    MemoryFrame,
    ProjectUnit,
    SiteSettings,
    SocialLink,
    Stat,
    StoryPart,
    Testimonial,
    WorkPageSettings,
)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class SiteContentTests(APITestCase):
    def setUp(self):
        self.site = SiteSettings.objects.create(
            name_ar="مشاري الرشيد",
            name_en="Meshari Alrasheed",
            tagline_ar="شعار",
            tagline_en="Tagline",
            hero_caption_ar="كابشن",
            hero_caption_en="Caption",
            hero_banner_text_ar="شلفا",
            hero_banner_text_en="Shalfa",
            logo_dark=make_test_image("ld.png"),
            logo_light=make_test_image("ll.png"),
            hero_bg=make_test_image("hb.png"),
            hero_stamp=make_test_image("hs.png"),
            hero_note_bg=make_test_image("hn.png"),
            hero_book_cover=make_test_image("hbc.png"),
            contact_heading_ar="تواصل",
            contact_heading_en="Contact",
            contact_subtitle_ar="تواصل معنا",
            contact_subtitle_en="Contact Us",
            contact_email="test@example.com",
            whatsapp_number="+966500000000",
            whatsapp_url="https://wa.me/966500000000",
            email_label_ar="إيميل",
            email_label_en="Email",
            whatsapp_label_ar="واتساب",
            whatsapp_label_en="WhatsApp",
            form_title_ar="أرسل",
            form_title_en="Send",
            name_label_ar="الاسم",
            name_label_en="Name",
            phone_label_ar="الجوال",
            phone_label_en="Phone",
            subject_label_ar="الموضوع",
            subject_label_en="Subject",
            message_label_ar="الرسالة",
            message_label_en="Message",
            submit_label_ar="إرسال",
            submit_label_en="Submit",
            draft_notice_ar="ملاحظة",
            draft_notice_en="Notice",
            footer_copyright_ar="حقوق",
            footer_copyright_en="Copyright",
            footer_built_note_ar="بني",
            footer_built_note_en="Built",
        )
        SocialLink.objects.create(
            site=self.site,
            platform=SocialLink.Platform.X,
            label_ar="إكس",
            label_en="X",
            handle="@meshari",
            url="https://x.com/meshari",
            order=1,
        )
        self.home = HomeSettings.objects.create(
            intro_title_ar="مقدمة",
            intro_title_en="Intro",
            intro_body_ar="نص",
            intro_body_en="Body",
            intro_cta_ar="اقرأ",
            intro_cta_en="Read",
            intro_portrait=make_test_image("ip.png"),
            experience_title_ar="الخبرات",
            experience_title_en="Experience",
            experience_subtitle_ar="وصف",
            experience_subtitle_en="Sub",
            numbers_title_ar="أرقام",
            numbers_title_en="Numbers",
            testimonials_title_ar="شهادات",
            testimonials_title_en="Testimonials",
            shalfa_title_ar="شلفا",
            shalfa_title_en="Shalfa",
            blog_title_ar="مدونة",
            blog_title_en="Blog",
            blog_view_all_ar="الكل",
            blog_view_all_en="All",
            glasgow_title_ar="غلاسكو",
            glasgow_title_en="Glasgow",
            glasgow_subtitle_ar="يوميات",
            glasgow_subtitle_en="Vlog",
            glasgow_bg=make_test_image("gb.png"),
            memories_title_ar="ذكريات",
            memories_title_en="Memories",
            memories_subtitle_ar="صور",
            memories_subtitle_en="Frames",
        )
        Stat.objects.create(
            slug_key="projects",
            value=35,
            suffix="+",
            label_ar="مشروع",
            label_en="Projects",
            is_published=True,
        )
        Stat.objects.create(
            slug_key="hidden-stat",
            value=99,
            suffix="+",
            label_ar="مخفي",
            label_en="Hidden",
            is_published=False,
        )
        Testimonial.objects.create(
            slug_key="t1",
            name_ar="أحمد",
            name_en="Ahmed",
            role_ar="إعلامي",
            role_en="Media",
            handle="@ahmed",
            avatar=make_test_image("av.png"),
            tweet_quote_ar="ممتاز",
            tweet_quote_en="Great",
            tweet_url="https://x.com/ahmed/status/1",
        )
        GlasgowReel.objects.create(
            code="reel1",
            title_ar="حلقة ١",
            title_en="Reel 1",
            thumbnail=make_test_image("r1.png"),
            url="https://instagram.com/reel/reel1/",
        )
        MemoryFrame.objects.create(
            slug_key="m1",
            image=make_test_image("m1.png"),
            alt_ar="صورة ١",
            alt_en="Photo 1",
        )
        self.about = AboutPageSettings.objects.create(
            intro_title_ar="عن",
            intro_title_en="About",
            intro_body_ar="نص",
            intro_body_en="Body",
            intro_cta_ar="المزيد",
            intro_cta_en="More",
            portrait=make_test_image("ap.png"),
            socials_title_ar="حسابات",
            socials_title_en="Socials",
            socials_subtitle_ar="تابع",
            socials_subtitle_en="Follow",
            education_title_ar="تعليم",
            education_title_en="Edu",
            education_degree_ar="بكالوريوس",
            education_degree_en="BA",
            education_logo=make_test_image("el.png"),
            education_details_ar="سطر ١",
            education_details_en="Line 1",
            his_excellency_title_ar="حفل",
            his_excellency_title_en="Ceremony",
            his_excellency_name_ar="د. أحمد",
            his_excellency_name_en="Dr. Ahmed",
        )
        StoryPart.objects.create(
            slug_key="s1",
            title_ar="جزء",
            title_en="Part",
            text_ar="نص",
            text_en="Text",
        )
        self.work_header = WorkPageSettings.objects.create(
            page_title_ar="الخبرات",
            page_title_en="Work",
            page_subtitle_ar="وصف",
            page_subtitle_en="Sub",
        )
        ExperiencePillar.objects.create(
            slug="corp",
            title_ar="اتصال",
            title_en="Corp",
            subtitle_ar="فرعي",
            subtitle_en="Sub",
            description_ar="وصف",
            description_en="Desc",
            cover=make_test_image("pil.png"),
            route="/work/corporate-communications",
        )
        sec = CorporateSection.objects.create(
            slug="sec1",
            title_ar="قسم",
            title_en="Section",
            summary_ar="ملخص",
            summary_en="Summary",
            cover=make_test_image("sec.png"),
        )
        ProjectUnit.objects.create(
            section=sec,
            slug="unit1",
            title_ar="وحدة",
            title_en="Unit",
            summary_ar="ملخص",
            summary_en="Summary",
            paragraphs_ar="فقرة",
            paragraphs_en="Paragraph",
            cover=make_test_image("unit.png"),
        )
        MediaProductionCard.objects.create(
            slug="podcasts",
            title_ar="بودكاست",
            title_en="Podcasts",
            description_ar="وصف",
            description_en="Desc",
            cover=make_test_image("mpc.png"),
            route="/podcasts",
        )
        MediaEventPhoto.objects.create(
            slug_key="ev1",
            image=make_test_image("ev1.png"),
            alt_ar="محفل ١",
            alt_en="Event 1",
        )

    def test_stat_bilingual_validation(self):
        bad = Stat(slug_key="bad", value=10, label_ar="عربي", label_en="")
        with self.assertRaises(ValidationError) as ctx:
            bad.full_clean()
        self.assertIn("label_en", ctx.exception.message_dict)

    def test_phase2_public_endpoints(self):
        for path in ("/api/v1/site/", "/api/v1/home/", "/api/v1/about/", "/api/v1/work/"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Failed {path}")
            self.assertIn("max-age=60", res.headers.get("Cache-Control", ""))

        home_res = self.client.get("/api/v1/home/")
        self.assertEqual(len(home_res.data["stats"]), 1)
        self.assertEqual(home_res.data["stats"][0]["slug_key"], "projects")
        self.assertTrue(home_res.data["glasgow_bg"].startswith("http"))

        work_res = self.client.get("/api/v1/work/")
        self.assertEqual(len(work_res.data["media_event_photos"]), 1)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class SiteContentAdminSmokeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser("sa_phase2", "sa2@example.com", "StrongPass!123")
        self.client.force_login(self.user)

    def test_admin_changelists_load(self):
        for url in [
            "/manage/site_content/sitesettings/",
            "/manage/site_content/homesettings/",
            "/manage/site_content/aboutpagesettings/",
            "/manage/site_content/workpagesettings/",
            "/manage/site_content/stat/",
            "/manage/site_content/testimonial/",
            "/manage/site_content/glasgowreel/",
            "/manage/site_content/memoryframe/",
            "/manage/site_content/storypart/",
            "/manage/site_content/experiencepillar/",
            "/manage/site_content/corporatesection/",
            "/manage/site_content/projectunit/",
            "/manage/site_content/mediaproductioncard/",
            "/manage/site_content/mediaeventphoto/",
            "/manage/site_content/entitylogo/",
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Admin failed for {url}")
