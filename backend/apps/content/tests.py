"""Tests for content models, validators, API views, admin smoke checks, and import command."""

import io
import json
import tempfile
from datetime import date
from pathlib import Path

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APITestCase

from apps.content.forms import ArticleAdminForm, PodcastAdminForm, SharePreviewAdminForm
from apps.content.models import Article, Book, Episode, Podcast, SharePreview
from apps.content.signals import ensure_editors_group
from apps.content.validators import extract_youtube_id, sanitize_article_html


def make_test_image(name="test.png", fmt="PNG", size=(200, 200), with_exif=False):
    buf = io.BytesIO()
    img = Image.new("RGB", size, color=(70, 146, 145))
    save_kwargs = {}
    if with_exif and fmt == "JPEG":
        exif = img.getexif()
        exif[271] = "TestCamera"  # Make tag
        save_kwargs["exif"] = exif.tobytes()
    img.save(buf, format=fmt, **save_kwargs)
    buf.seek(0)
    content_type = f"image/{fmt.lower()}"
    return SimpleUploadedFile(name, buf.read(), content_type=content_type)


def make_test_pdf(name="release.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n", content_type="application/pdf")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ContentModelAndValidatorTests(TestCase):
    def test_youtube_id_extraction_variants(self):
        self.assertEqual(extract_youtube_id("https://youtu.be/agWxw1L9uo0"), "agWxw1L9uo0")
        self.assertEqual(
            extract_youtube_id("https://www.youtube.com/watch?v=8wEtXVQ7WxE&feature=share"),
            "8wEtXVQ7WxE",
        )
        self.assertEqual(
            extract_youtube_id("https://www.youtube.com/shorts/MNj_uKy-mkg"),
            "MNj_uKy-mkg",
        )
        self.assertEqual(
            extract_youtube_id("https://www.youtube-nocookie.com/embed/mR_R1qh3h2k"),
            "mR_R1qh3h2k",
        )
        with self.assertRaises(ValidationError):
            extract_youtube_id("https://vimeo.com/123456789")
        with self.assertRaises(ValidationError):
            extract_youtube_id("https://www.youtube.com/watch?v=short")

    def test_podcast_bilingual_rule_model_and_form(self):
        podcast = Podcast(
            slug="missing-en",
            name_ar="بودكاست اختبار",
            name_en="",
            description_ar="وصف عربي",
            description_en="English description",
            logo=make_test_image("logo.png"),
        )
        with self.assertRaises(ValidationError) as ctx:
            podcast.full_clean()
        self.assertIn("name_en", ctx.exception.message_dict)

        form = PodcastAdminForm(
            data={
                "slug": "form-test",
                "name_ar": "عنوان",
                "name_en": "",
                "description_ar": "وصف",
                "description_en": "Description",
                "status": "live",
                "order": 1,
                "is_published": True,
            },
            files={"logo": make_test_image("logo2.png")},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("name_en", form.errors)

    def test_optional_bilingual_pair_validation(self):
        podcast = Podcast.objects.create(
            slug="pair-show",
            name_ar="عرض",
            name_en="Show",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("p.png"),
        )
        ep = Episode(
            podcast=podcast,
            title_ar="حلقة ١",
            title_en="",
            youtube_url="https://youtu.be/agWxw1L9uo0",
        )
        with self.assertRaises(ValidationError) as ctx:
            ep.full_clean()
        self.assertIn("title_en", ctx.exception.message_dict)

    def test_episode_unique_youtube_per_podcast(self):
        podcast = Podcast.objects.create(
            slug="uniq-show",
            name_ar="عرض",
            name_en="Show",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("p2.png"),
        )
        ep1 = Episode(podcast=podcast, youtube_url="https://youtu.be/agWxw1L9uo0")
        ep1.full_clean()
        ep1.save()

        ep2 = Episode(podcast=podcast, youtube_url="https://www.youtube.com/watch?v=agWxw1L9uo0")
        with self.assertRaises(ValidationError) as ctx:
            ep2.full_clean()
        self.assertIn("youtube_url", ctx.exception.message_dict)

    def test_image_validation_and_exif_stripping(self):
        # Corrupt file rejected
        bad_podcast = Podcast(
            slug="bad-img",
            name_ar="عربي",
            name_en="English",
            description_ar="وصف",
            description_en="Desc",
            logo=SimpleUploadedFile("bad.png", b"not-an-image", content_type="image/png"),
        )
        with self.assertRaises(ValidationError) as ctx:
            bad_podcast.full_clean()
        self.assertIn("logo", ctx.exception.message_dict)

        # Tiny dimensions rejected
        tiny_podcast = Podcast(
            slug="tiny-img",
            name_ar="عربي",
            name_en="English",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("tiny.png", size=(10, 10)),
        )
        with self.assertRaises(ValidationError):
            tiny_podcast.full_clean()

        # EXIF stripped on JPEG save
        jpg_with_exif = make_test_image("photo.jpg", fmt="JPEG", size=(200, 200), with_exif=True)
        good = Podcast.objects.create(
            slug="exif-clean",
            name_ar="عربي",
            name_en="English",
            description_ar="وصف",
            description_en="Desc",
            logo=jpg_with_exif,
        )
        with Image.open(good.logo.path) as saved_img:
            self.assertEqual(len(saved_img.getexif()), 0)

    def test_article_html_sanitizing_and_reading_minutes(self):
        dirty = '<p>Hello world</p><script>alert(1)</script><a href="https://example.com" onclick="evil()">Link</a>'
        cleaned = sanitize_article_html(dirty)
        self.assertNotIn("<script", cleaned)
        self.assertNotIn("onclick", cleaned)
        self.assertIn("<p>Hello world</p>", cleaned)

        words = " ".join(["word"] * 360)
        article = Article.objects.create(
            slug="sanitized-article",
            title_ar="مقال",
            title_en="Article",
            excerpt_ar="ملخص",
            excerpt_en="Summary",
            body_ar=f"<p>{words}</p><script>bad()</script>",
            body_en=f"<p>{words}</p>",
            cover=make_test_image("art.png"),
        )
        self.assertNotIn("<script", article.body_ar)
        self.assertEqual(article.reading_minutes, 2)

    def test_slug_uniqueness(self):
        Podcast.objects.create(
            slug="same-slug",
            name_ar="أول",
            name_en="First",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("s1.png"),
        )
        dup = Podcast(
            slug="same-slug",
            name_ar="ثاني",
            name_en="Second",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("s2.png"),
        )
        with self.assertRaises(ValidationError) as ctx:
            dup.full_clean()
        self.assertIn("slug", ctx.exception.message_dict)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ContentAPITests(APITestCase):
    def setUp(self):
        self.live_podcast = Podcast.objects.create(
            slug="the-podcast-track",
            name_ar="مسار البودكاست",
            name_en="the podcast Track",
            description_ar="وصف عربي",
            description_en="English description",
            company_name_ar="ميديا تيرتلز",
            company_name_en="Media Turtles",
            logo=make_test_image("track.webp", fmt="WEBP"),
            status=Podcast.Status.LIVE,
            order=1,
            is_published=True,
        )
        Episode.objects.create(
            podcast=self.live_podcast,
            title_ar="الحلقة ١",
            title_en="Episode 1",
            youtube_url="https://youtu.be/agWxw1L9uo0",
            order=1,
            is_published=True,
        )
        Episode.objects.create(
            podcast=self.live_podcast,
            title_ar="مسودة",
            title_en="Draft",
            youtube_url="https://youtu.be/8wEtXVQ7WxE",
            order=2,
            is_published=False,
        )
        self.hidden_podcast = Podcast.objects.create(
            slug="hidden-show",
            name_ar="مخفي",
            name_en="Hidden",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("hidden.png"),
            is_published=False,
        )

        for idx in range(1, 5):
            Article.objects.create(
                slug=f"article-{idx}",
                title_ar=f"مقال {idx}",
                title_en=f"Article {idx}",
                excerpt_ar=f"ملخص {idx}",
                excerpt_en=f"Excerpt {idx}",
                body_ar=f"<p>محتوى عربي {idx}</p>",
                body_en=f"<p>English body {idx}</p>",
                cover=make_test_image(f"a{idx}.png"),
                published_at=date(2026, 1, idx),
                order=idx,
                is_published=(idx != 4),
            )

        Book.objects.create(
            title_ar="كتاب شلفا",
            title_en="Shalfa Book",
            subtitle_ar="إصدار",
            subtitle_en="Release",
            cover=make_test_image("book.png"),
            pdf_file=make_test_pdf("book.pdf"),
            order=1,
            is_published=True,
        )
        Book.objects.create(
            title_ar="كتاب مخفي",
            title_en="Hidden Book",
            cover=make_test_image("book2.png"),
            url="https://example.com/hidden.pdf",
            order=2,
            is_published=False,
        )

    def test_podcasts_list_and_detail(self):
        res = self.client.get("/api/v1/podcasts/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("max-age=60", res.headers.get("Cache-Control", ""))
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["slug"], "the-podcast-track")
        self.assertEqual(res.data[0]["episode_count"], 1)
        self.assertTrue(res.data[0]["logo"].startswith("http"))

        detail = self.client.get("/api/v1/podcasts/the-podcast-track/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["episodes"]), 1)
        self.assertEqual(detail.data["episodes"][0]["youtube_id"], "agWxw1L9uo0")

        hidden = self.client.get("/api/v1/podcasts/hidden-show/")
        self.assertEqual(hidden.status_code, 404)

    def test_articles_paginated_detail_and_related(self):
        res = self.client.get("/api/v1/articles/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("max-age=60", res.headers.get("Cache-Control", ""))
        self.assertEqual(res.data["count"], 3)
        self.assertEqual(len(res.data["results"]), 3)

        detail = self.client.get("/api/v1/articles/article-1/")
        self.assertEqual(detail.status_code, 200)
        self.assertIn("body_ar", detail.data)
        self.assertIn("body_en", detail.data)
        self.assertEqual(len(detail.data["related"]), 2)

        hidden = self.client.get("/api/v1/articles/article-4/")
        self.assertEqual(hidden.status_code, 404)

    def test_books_list_and_health(self):
        res = self.client.get("/api/v1/books/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 1)
        self.assertTrue(res.data[0]["url"].startswith("http"))

        health = self.client.get("/api/v1/health/")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.data, {"status": "ok", "database": "ok"})


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class AdminSmokeAndPermissionsTests(TestCase):
    def setUp(self):
        ensure_editors_group()
        self.superuser = User.objects.create_superuser("admin", "admin@example.com", "StrongPass!123")
        self.editor = User.objects.create_user(
            "editor", "editor@example.com", "StrongPass!123", is_staff=True
        )
        self.editor.groups.add(Group.objects.get(name="Editors"))

        self.podcast = Podcast.objects.create(
            slug="smoke-show",
            name_ar="عرض",
            name_en="Show",
            description_ar="وصف",
            description_en="Desc",
            logo=make_test_image("smoke.png"),
        )
        self.article = Article.objects.create(
            slug="smoke-article",
            title_ar="مقال",
            title_en="Article",
            excerpt_ar="ملخص",
            excerpt_en="Excerpt",
            body_ar="<p>نص عربي</p>",
            body_en="<p>English text</p>",
            cover=make_test_image("smoke-art.png"),
        )
        self.book = Book.objects.create(
            title_ar="كتاب",
            title_en="Book",
            cover=make_test_image("smoke-book.png"),
            pdf_file=make_test_pdf("smoke.pdf"),
        )

    def test_admin_pages_and_rtl_widgets(self):
        self.client.force_login(self.superuser)
        urls = [
            "/manage/",
            "/manage/content/podcast/",
            "/manage/content/podcast/add/",
            f"/manage/content/podcast/{self.podcast.pk}/change/",
            "/manage/content/article/",
            f"/manage/content/article/{self.article.pk}/change/",
            "/manage/content/book/",
            f"/manage/content/book/{self.book.pk}/change/",
            "/manage/contact/contactmessage/",
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed loading {url}")

        # Verify RTL attribute on Arabic inputs and LTR on English inputs
        podcast_form_resp = self.client.get(f"/manage/content/podcast/{self.podcast.pk}/change/")
        html = podcast_form_resp.content.decode("utf-8")
        self.assertIn('name="name_ar"', html)
        self.assertIn('dir="rtl"', html)
        self.assertIn('name="name_en"', html)
        self.assertIn('dir="ltr"', html)

        # TinyMCE article form exposes RTL config for body_ar and LTR for body_en
        form = ArticleAdminForm()
        self.assertEqual(form.fields["body_ar"].widget.mce_attrs["directionality"], "rtl")
        self.assertEqual(form.fields["body_en"].widget.mce_attrs["directionality"], "ltr")

    def test_editors_group_permissions(self):
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get("/manage/content/podcast/").status_code, 200)
        self.assertEqual(self.client.get("/manage/content/article/").status_code, 200)
        self.assertEqual(self.client.get("/manage/content/book/").status_code, 200)
        self.assertEqual(self.client.get("/manage/contact/contactmessage/").status_code, 200)
        self.assertEqual(self.client.get("/manage/contact/contactmessage/add/").status_code, 403)
        self.assertEqual(self.client.get("/manage/auth/user/").status_code, 403)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ImportFrontendContentTests(TestCase):
    def test_import_command_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            fe = Path(tmp)
            for lang in ("ar", "en"):
                (fe / "src" / "content" / lang).mkdir(parents=True)
            (fe / "public" / "assets").mkdir(parents=True)

            # Create tiny valid assets
            logo_file = fe / "public" / "assets" / "logo.png"
            Image.new("RGB", (120, 120), color=(70, 146, 145)).save(logo_file, format="PNG")
            cover_file = fe / "public" / "assets" / "cover.png"
            Image.new("RGB", (240, 160), color=(228, 24, 26)).save(cover_file, format="PNG")
            pdf_file = fe / "public" / "assets" / "book.pdf"
            pdf_file.write_bytes(b"%PDF-1.4\n%%EOF\n")

            (fe / "src" / "content" / "ar" / "podcasts.json").write_text(
                json.dumps(
                    [
                        {
                            "slug": "demo-pod",
                            "order": 1,
                            "title": "بودكاست تجريبي",
                            "logo": "/assets/logo.png",
                            "companyName": "شركة",
                            "description": "وصف البودكاست",
                            "status": "live",
                            "episodes": [
                                {
                                    "id": "ep-1",
                                    "title": "الحلقة ١",
                                    "youtubeId": "agWxw1L9uo0",
                                    "edition": "الموسم ١",
                                    "year": "2025",
                                    "order": 1,
                                }
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (fe / "src" / "content" / "en" / "podcasts.json").write_text(
                json.dumps(
                    [
                        {
                            "slug": "demo-pod",
                            "order": 1,
                            "title": "Demo Podcast",
                            "logo": "/assets/logo.png",
                            "companyName": "Company",
                            "description": "Podcast description",
                            "status": "live",
                            "episodes": [
                                {
                                    "id": "ep-1",
                                    "title": "Episode 1",
                                    "youtubeId": "agWxw1L9uo0",
                                    "edition": "Season 1",
                                    "year": "2025",
                                    "order": 1,
                                }
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (fe / "src" / "content" / "ar" / "articles.json").write_text(
                json.dumps(
                    [
                        {
                            "slug": "demo-art",
                            "title": "مقال تجريبي",
                            "cover": "/assets/cover.png",
                            "excerpt": "ملخص",
                            "publishedAt": "2026",
                            "order": 1,
                            "body": ["فقرة أولى", "فقرة ثانية"],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (fe / "src" / "content" / "en" / "articles.json").write_text(
                json.dumps(
                    [
                        {
                            "slug": "demo-art",
                            "title": "Demo Article",
                            "cover": "/assets/cover.png",
                            "excerpt": "Summary",
                            "publishedAt": "2026",
                            "order": 1,
                            "body": ["First paragraph", "Second paragraph"],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (fe / "src" / "content" / "ar" / "home.json").write_text(
                json.dumps(
                    {
                        "shalfaReleases": [
                            {
                                "id": "b1",
                                "title": "كتاب شلفا",
                                "subtitle": "إصدار شلفا",
                                "cover": "/assets/cover.png",
                                "pdfUrl": "/assets/book.pdf",
                                "order": 1,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            (fe / "src" / "content" / "en" / "home.json").write_text(
                json.dumps(
                    {
                        "shalfaReleases": [
                            {
                                "id": "b1",
                                "title": "Shalfa Book",
                                "subtitle": "Shalfa Release",
                                "cover": "/assets/cover.png",
                                "pdfUrl": "/assets/book.pdf",
                                "order": 1,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            call_command("import_frontend_content", frontend_dir=str(fe))
            call_command("import_frontend_content", frontend_dir=str(fe))

            self.assertEqual(Podcast.objects.count(), 1)
            self.assertEqual(Episode.objects.count(), 1)
            self.assertEqual(Article.objects.count(), 1)
            self.assertEqual(Book.objects.count(), 1)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class SharePreviewTests(APITestCase):
    def test_optional_bilingual_pair_validation(self):
        preview = SharePreview(
            section=SharePreview.Section.BLOG,
            image=make_test_image("blog-preview.png", size=(300, 200)),
            title_ar="مدونة مشاري",
            title_en="",
        )
        with self.assertRaises(ValidationError) as ctx:
            preview.full_clean()
        self.assertIn("title_en", ctx.exception.message_dict)

        form = SharePreviewAdminForm(
            data={
                "section": SharePreview.Section.ABOUT,
                "title_ar": "",
                "title_en": "About Meshari",
                "is_active": True,
            },
            files={"image": make_test_image("about-preview.png", size=(300, 200))},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("title_ar", form.errors)

    def test_exif_stripped_on_share_preview_save(self):
        preview = SharePreview.objects.create(
            section=SharePreview.Section.HOME,
            image=make_test_image("home-og.jpg", fmt="JPEG", size=(300, 200), with_exif=True),
        )
        with Image.open(preview.image.path) as saved:
            self.assertEqual(len(saved.getexif()), 0)

    def test_share_preview_api_list_and_by_section(self):
        active = SharePreview.objects.create(
            section=SharePreview.Section.BLOG,
            image=make_test_image("blog-og.png", size=(300, 200)),
            title_ar="المدونة الخاصة",
            title_en="Custom Blog",
            description_ar="وصف عربي",
            description_en="English description",
            is_active=True,
        )
        SharePreview.objects.create(
            section=SharePreview.Section.ABOUT,
            image=make_test_image("about-og.png", size=(300, 200)),
            is_active=False,
        )

        list_res = self.client.get("/api/v1/share-previews/")
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.data), 1)
        self.assertEqual(list_res.data[0]["section"], "/blog")
        self.assertEqual(list_res.data[0]["title_ar"], "المدونة الخاصة")
        self.assertIn("http://testserver/media/", list_res.data[0]["image"])

        by_sec = self.client.get("/api/v1/share-previews/by-section/", {"path": "/blog/"})
        self.assertEqual(by_sec.status_code, 200)
        self.assertEqual(by_sec.data["section"], active.section)
        self.assertEqual(by_sec.data["title_en"], "Custom Blog")

        inactive_res = self.client.get("/api/v1/share-previews/by-section/", {"path": "/about"})
        self.assertEqual(inactive_res.status_code, 404)

        missing_param = self.client.get("/api/v1/share-previews/by-section/")
        self.assertEqual(missing_param.status_code, 400)

    def test_share_preview_admin_and_editors_permissions(self):
        ensure_editors_group()
        editors = Group.objects.get(name="Editors")
        self.assertTrue(
            editors.permissions.filter(codename="add_sharepreview").exists()
        )
        self.assertTrue(
            editors.permissions.filter(codename="change_sharepreview").exists()
        )

        admin_user = User.objects.create_superuser("ogadmin", "og@example.com", "StrongPass!234")
        self.client.force_login(admin_user)
        resp = self.client.get("/manage/content/sharepreview/")
        self.assertEqual(resp.status_code, 200)
        add_resp = self.client.get("/manage/content/sharepreview/add/")
        self.assertEqual(add_resp.status_code, 200)
