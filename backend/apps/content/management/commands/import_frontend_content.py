"""Idempotent management command to import podcasts, articles, and Shalfa books from the frontend."""

from __future__ import annotations

import html
import json
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.content.models import Article, Book, Episode, Podcast
from apps.site_content.models import (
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


def parse_publish_date(raw: str | None) -> date:
    if not raw:
        return date(2026, 1, 1)
    raw = str(raw).strip()
    if len(raw) == 4 and raw.isdigit():
        return date(int(raw), 1, 1)
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return date(2026, 1, 1)


def paragraphs_to_html(paragraphs: list[str] | str) -> str:
    if isinstance(paragraphs, str):
        return paragraphs
    return "".join(f"<p>{html.escape(p.strip())}</p>" for p in paragraphs if p.strip())


def resolve_public_asset(frontend_dir: Path, web_path: str | None) -> Path | None:
    if not web_path or not web_path.startswith("/"):
        return None
    rel = web_path.lstrip("/")
    candidate = frontend_dir / "public" / rel
    if candidate.is_file():
        return candidate
    return None


def attach_file_if_missing(instance, field_name: str, asset_path: Path | None) -> None:
    if not asset_path or not asset_path.is_file():
        return
    field = getattr(instance, field_name)
    if field and field.name:
        return
    with asset_path.open("rb") as fh:
        field.save(asset_path.name, File(fh), save=False)


class Command(BaseCommand):
    help = "Import existing podcasts, episodes, articles, and Shalfa books from the React frontend (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--frontend-dir",
            default=str(settings.FRONTEND_DIR),
            help="Path to the masharii_portfolio frontend directory.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        frontend_dir = Path(options["frontend_dir"]).resolve()
        content_dir = frontend_dir / "src" / "content"
        if not content_dir.is_dir():
            raise CommandError(f"Frontend content directory not found: {content_dir}")

        ar_podcasts = json.loads((content_dir / "ar" / "podcasts.json").read_text(encoding="utf-8"))
        en_podcasts = json.loads((content_dir / "en" / "podcasts.json").read_text(encoding="utf-8"))
        ar_articles = json.loads((content_dir / "ar" / "articles.json").read_text(encoding="utf-8"))
        en_articles = json.loads((content_dir / "en" / "articles.json").read_text(encoding="utf-8"))
        ar_home = json.loads((content_dir / "ar" / "home.json").read_text(encoding="utf-8"))
        en_home = json.loads((content_dir / "en" / "home.json").read_text(encoding="utf-8"))

        counts = {
            "podcasts": self._import_podcasts(frontend_dir, ar_podcasts, en_podcasts),
            "articles": self._import_articles(frontend_dir, ar_articles, en_articles),
            "books": self._import_books(
                frontend_dir,
                ar_home.get("shalfaReleases", []),
                en_home.get("shalfaReleases", []),
            ),
        }

        if (content_dir / "ar" / "site.json").is_file() and (content_dir / "en" / "site.json").is_file():
            ar_site = json.loads((content_dir / "ar" / "site.json").read_text(encoding="utf-8"))
            en_site = json.loads((content_dir / "en" / "site.json").read_text(encoding="utf-8"))
            self._import_site(frontend_dir, ar_site, en_site)

        if "introTitle" in ar_home and "introTitle" in en_home:
            self._import_home(frontend_dir, ar_home, en_home)

        has_about = (content_dir / "ar" / "about.json").is_file() and (content_dir / "en" / "about.json").is_file()
        has_work = (content_dir / "ar" / "work.json").is_file() and (content_dir / "en" / "work.json").is_file()
        ar_about = json.loads((content_dir / "ar" / "about.json").read_text(encoding="utf-8")) if has_about else {}
        en_about = json.loads((content_dir / "en" / "about.json").read_text(encoding="utf-8")) if has_about else {}
        ar_work = json.loads((content_dir / "ar" / "work.json").read_text(encoding="utf-8")) if has_work else {}
        en_work = json.loads((content_dir / "en" / "work.json").read_text(encoding="utf-8")) if has_work else {}

        logos_by_path = (
            self._import_entity_logos(frontend_dir, ar_about, en_about, ar_work, en_work)
            if (has_about or has_work)
            else {}
        )
        if has_about:
            self._import_about(frontend_dir, ar_about, en_about, logos_by_path)
        if has_work:
            self._import_work(frontend_dir, ar_work, en_work, logos_by_path)

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete: {counts['podcasts']} podcasts, "
                f"{counts['articles']} articles, {counts['books']} Shalfa books, "
                "plus Site, Home, About, and Work sections."
            )
        )

    def _import_podcasts(self, frontend_dir: Path, ar_list: list[dict], en_list: list[dict]) -> int:
        en_by_slug = {item["slug"]: item for item in en_list}
        processed = 0

        for ar_item in ar_list:
            slug = ar_item["slug"]
            en_item = en_by_slug.get(slug)
            if not en_item:
                raise CommandError(f"Missing English podcast entry for slug '{slug}'.")

            podcast, _ = Podcast.objects.get_or_create(
                slug=slug,
                defaults={
                    "name_ar": ar_item["title"],
                    "name_en": en_item["title"],
                    "description_ar": ar_item["description"],
                    "description_en": en_item["description"],
                    "company_name_ar": ar_item.get("companyName", ""),
                    "company_name_en": en_item.get("companyName", ""),
                    "director_caption_ar": ar_item.get("hostDirectorCaption", ""),
                    "director_caption_en": en_item.get("hostDirectorCaption", ""),
                    "status": ar_item.get("status", Podcast.Status.LIVE),
                    "order": ar_item.get("order", 0),
                    "is_published": True,
                },
            )
            podcast.name_ar = ar_item["title"]
            podcast.name_en = en_item["title"]
            podcast.description_ar = ar_item["description"]
            podcast.description_en = en_item["description"]
            podcast.company_name_ar = ar_item.get("companyName", "")
            podcast.company_name_en = en_item.get("companyName", "")
            podcast.director_caption_ar = ar_item.get("hostDirectorCaption", "")
            podcast.director_caption_en = en_item.get("hostDirectorCaption", "")
            podcast.status = ar_item.get("status", Podcast.Status.LIVE)
            podcast.order = ar_item.get("order", 0)
            podcast.is_published = True

            attach_file_if_missing(
                podcast, "logo", resolve_public_asset(frontend_dir, ar_item.get("logo"))
            )
            attach_file_if_missing(
                podcast,
                "director_photo",
                resolve_public_asset(frontend_dir, ar_item.get("hostDirectorPhoto")),
            )
            podcast.full_clean()
            podcast.save()

            en_eps_by_id = {ep["id"]: ep for ep in en_item.get("episodes", [])}
            for ar_ep in ar_item.get("episodes", []):
                en_ep = en_eps_by_id.get(ar_ep["id"], ar_ep)
                yt_id = (ar_ep.get("youtubeId") or "").strip()
                yt_url = f"https://www.youtube.com/watch?v={yt_id}" if yt_id else ""

                if yt_id:
                    episode = Episode.objects.filter(podcast=podcast, youtube_id=yt_id).first()
                else:
                    episode = Episode.objects.filter(
                        podcast=podcast, title_en=en_ep.get("title", ""), order=ar_ep.get("order", 0)
                    ).first()

                if episode is None:
                    episode = Episode(podcast=podcast)

                episode.title_ar = ar_ep.get("title", "")
                episode.title_en = en_ep.get("title", "")
                episode.youtube_url = yt_url
                episode.edition_ar = ar_ep.get("edition", "")
                episode.edition_en = en_ep.get("edition", "")
                episode.year = str(ar_ep.get("year", ""))
                episode.order = ar_ep.get("order", 0)
                episode.is_published = True

                cover_asset = resolve_public_asset(frontend_dir, ar_ep.get("cover"))
                attach_file_if_missing(episode, "cover", cover_asset)

                episode.full_clean()
                episode.save()

            processed += 1

        return processed

    def _import_articles(self, frontend_dir: Path, ar_list: list[dict], en_list: list[dict]) -> int:
        en_by_slug = {item["slug"]: item for item in en_list}
        processed = 0

        for ar_item in ar_list:
            slug = ar_item["slug"]
            en_item = en_by_slug.get(slug)
            if not en_item:
                raise CommandError(f"Missing English article entry for slug '{slug}'.")

            body_ar = paragraphs_to_html(ar_item.get("body", []))
            body_en = paragraphs_to_html(en_item.get("body", []))
            pub_date = parse_publish_date(ar_item.get("publishedAt"))

            article = Article.objects.filter(slug=slug).first() or Article(slug=slug)
            article.title_ar = ar_item["title"]
            article.title_en = en_item["title"]
            article.excerpt_ar = ar_item["excerpt"]
            article.excerpt_en = en_item["excerpt"]
            article.body_ar = body_ar
            article.body_en = body_en
            article.published_at = pub_date
            article.order = ar_item.get("order", 0)
            article.is_published = True

            attach_file_if_missing(
                article, "cover", resolve_public_asset(frontend_dir, ar_item.get("cover"))
            )
            article.full_clean()
            article.save()
            processed += 1

        return processed

    def _import_books(self, frontend_dir: Path, ar_list: list[dict], en_list: list[dict]) -> int:
        en_by_id = {item["id"]: item for item in en_list}
        processed = 0

        for ar_item in ar_list:
            en_item = en_by_id.get(ar_item["id"])
            if not en_item:
                raise CommandError(f"Missing English Shalfa release entry for id '{ar_item['id']}'.")

            book = Book.objects.filter(title_en=en_item["title"]).first() or Book()
            book.title_ar = ar_item["title"]
            book.title_en = en_item["title"]
            book.subtitle_ar = ar_item.get("subtitle", "")
            book.subtitle_en = en_item.get("subtitle", "")
            book.order = ar_item.get("order", 0)
            book.is_published = True
            book.published_at = date(2026, 1, 1)

            attach_file_if_missing(
                book, "cover", resolve_public_asset(frontend_dir, ar_item.get("cover"))
            )
            pdf_asset = resolve_public_asset(frontend_dir, ar_item.get("pdfUrl") or ar_item.get("url"))
            if pdf_asset:
                attach_file_if_missing(book, "pdf_file", pdf_asset)
            elif (ar_item.get("url") or "").startswith("http"):
                book.url = ar_item["url"]

            book.full_clean()
            book.save()
            processed += 1

        return processed

    def _import_site(self, frontend_dir: Path, ar: dict, en: dict) -> None:
        site = SiteSettings.objects.first() or SiteSettings()
        site.name_ar = ar["name"]
        site.name_en = en["name"]
        site.tagline_ar = ar["tagline"]
        site.tagline_en = en["tagline"]
        site.hero_caption_ar = ar["heroCaption"]
        site.hero_caption_en = en["heroCaption"]
        site.hero_banner_text_ar = ar["heroBannerText"]
        site.hero_banner_text_en = en["heroBannerText"]

        for field_name, json_key in [
            ("logo_dark", "logoDark"),
            ("logo_light", "logoLight"),
            ("hero_bg", "heroBg"),
            ("hero_stamp", "heroStamp"),
            ("hero_note_bg", "heroNoteBg"),
            ("hero_book_cover", "heroBookCover"),
        ]:
            attach_file_if_missing(site, field_name, resolve_public_asset(frontend_dir, ar.get(json_key)))

        for key in ("home", "about", "work", "podcasts", "blog", "contact"):
            setattr(site, f"nav_{key}_ar", ar["nav"][key])
            setattr(site, f"nav_{key}_en", en["nav"][key])

        ar_c, en_c = ar["contact"], en["contact"]
        site.contact_heading_ar = ar_c["heading"]
        site.contact_heading_en = en_c["heading"]
        site.contact_subtitle_ar = ar_c["subtitle"]
        site.contact_subtitle_en = en_c["subtitle"]
        site.contact_email = ar_c["email"]
        site.whatsapp_number = ar_c["whatsappNumber"]
        site.whatsapp_url = ar_c["whatsappUrl"]
        site.email_label_ar = ar_c["emailLabel"]
        site.email_label_en = en_c["emailLabel"]
        site.whatsapp_label_ar = ar_c["whatsappLabel"]
        site.whatsapp_label_en = en_c["whatsappLabel"]
        site.form_title_ar = ar_c["formTitle"]
        site.form_title_en = en_c["formTitle"]
        site.name_label_ar = ar_c["nameLabel"]
        site.name_label_en = en_c["nameLabel"]
        site.phone_label_ar = ar_c["phoneLabel"]
        site.phone_label_en = en_c["phoneLabel"]
        site.subject_label_ar = ar_c["subjectLabel"]
        site.subject_label_en = en_c["subjectLabel"]
        site.message_label_ar = ar_c["messageLabel"]
        site.message_label_en = en_c["messageLabel"]
        site.submit_label_ar = ar_c["submitLabel"]
        site.submit_label_en = en_c["submitLabel"]
        site.draft_notice_ar = ar_c["draftNotice"]
        site.draft_notice_en = en_c["draftNotice"]
        site.footer_copyright_ar = ar["footer"]["copyright"]
        site.footer_copyright_en = en["footer"]["copyright"]
        site.footer_built_note_ar = ar["footer"]["builtNote"]
        site.footer_built_note_en = en["footer"]["builtNote"]
        site.save()

        en_socials = {s["platform"]: s for s in en.get("socials", [])}
        for idx, ar_s in enumerate(ar.get("socials", []), start=1):
            en_s = en_socials.get(ar_s["platform"], ar_s)
            SocialLink.objects.update_or_create(
                site=site,
                platform=ar_s["platform"],
                defaults={
                    "label_ar": ar_s["label"],
                    "label_en": en_s["label"],
                    "handle": ar_s["handle"],
                    "url": ar_s["url"],
                    "order": idx,
                    "is_published": True,
                },
            )

    def _import_home(self, frontend_dir: Path, ar: dict, en: dict) -> None:
        home = HomeSettings.objects.first() or HomeSettings()
        home.intro_title_ar = ar["introTitle"]
        home.intro_title_en = en["introTitle"]
        home.intro_body_ar = ar["introBody"]
        home.intro_body_en = en["introBody"]
        home.intro_cta_ar = ar["introCta"]
        home.intro_cta_en = en["introCta"]
        attach_file_if_missing(home, "intro_portrait", resolve_public_asset(frontend_dir, ar.get("introPortrait")))
        home.experience_title_ar = ar["experienceTitle"]
        home.experience_title_en = en["experienceTitle"]
        home.experience_subtitle_ar = ar["experienceSubtitle"]
        home.experience_subtitle_en = en["experienceSubtitle"]
        home.numbers_title_ar = ar["numbersTitle"]
        home.numbers_title_en = en["numbersTitle"]
        home.testimonials_title_ar = ar["testimonialsTitle"]
        home.testimonials_title_en = en["testimonialsTitle"]
        home.shalfa_title_ar = ar["shalfaTitle"]
        home.shalfa_title_en = en["shalfaTitle"]
        home.blog_title_ar = ar["blogTitle"]
        home.blog_title_en = en["blogTitle"]
        home.blog_view_all_ar = ar["blogViewAll"]
        home.blog_view_all_en = en["blogViewAll"]
        home.glasgow_title_ar = ar["glasgowTitle"]
        home.glasgow_title_en = en["glasgowTitle"]
        home.glasgow_subtitle_ar = ar["glasgowSubtitle"]
        home.glasgow_subtitle_en = en["glasgowSubtitle"]
        attach_file_if_missing(home, "glasgow_bg", resolve_public_asset(frontend_dir, "/assets/glasgow/bg.webp"))
        home.memories_title_ar = ar["memoriesTitle"]
        home.memories_title_en = en["memoriesTitle"]
        home.memories_subtitle_ar = ar["memoriesSubtitle"]
        home.memories_subtitle_en = en["memoriesSubtitle"]
        home.save()

        en_stats = {s["id"]: s for s in en.get("stats", [])}
        for idx, ar_s in enumerate(ar.get("stats", []), start=1):
            en_s = en_stats.get(ar_s["id"], ar_s)
            Stat.objects.update_or_create(
                slug_key=ar_s["id"],
                defaults={
                    "value": ar_s["value"],
                    "prefix": ar_s.get("prefix", ""),
                    "suffix": ar_s.get("suffix", ""),
                    "unit_ar": ar_s.get("unit", ""),
                    "unit_en": en_s.get("unit", ""),
                    "label_ar": ar_s["label"],
                    "label_en": en_s["label"],
                    "color": ar_s.get("color", "primary"),
                    "order": idx,
                    "is_published": True,
                },
            )

        en_tests = {t["id"]: t for t in en.get("testimonials", [])}
        for ar_t in ar.get("testimonials", []):
            en_t = en_tests.get(ar_t["id"], ar_t)
            obj, _ = Testimonial.objects.update_or_create(
                slug_key=ar_t["id"],
                defaults={
                    "name_ar": ar_t["name"],
                    "name_en": en_t["name"],
                    "role_ar": ar_t["role"],
                    "role_en": en_t["role"],
                    "handle": ar_t["handle"],
                    "tweet_quote_ar": ar_t.get("tweetQuote", ""),
                    "tweet_quote_en": en_t.get("tweetQuote", ""),
                    "tweet_url": ar_t["tweetUrl"],
                    "order": ar_t.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(obj, "avatar", resolve_public_asset(frontend_dir, ar_t.get("avatar")))
            obj.save()

        en_reels = {r["id"]: r for r in en.get("glasgowReels", [])}
        for ar_r in ar.get("glasgowReels", []):
            en_r = en_reels.get(ar_r["id"], ar_r)
            obj, _ = GlasgowReel.objects.update_or_create(
                code=ar_r["code"],
                defaults={
                    "title_ar": ar_r["title"],
                    "title_en": en_r["title"],
                    "url": ar_r["url"],
                    "order": ar_r.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(obj, "thumbnail", resolve_public_asset(frontend_dir, ar_r.get("thumbnail")))
            obj.save()

        en_mems = {m["id"]: m for m in en.get("memories", [])}
        for ar_m in ar.get("memories", []):
            en_m = en_mems.get(ar_m["id"], ar_m)
            obj, _ = MemoryFrame.objects.update_or_create(
                slug_key=ar_m["id"],
                defaults={
                    "alt_ar": ar_m["alt"],
                    "alt_en": en_m["alt"],
                    "caption_ar": ar_m.get("caption", ""),
                    "caption_en": en_m.get("caption", ""),
                    "order": ar_m.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(obj, "image", resolve_public_asset(frontend_dir, ar_m.get("src")))
            obj.save()

    def _import_entity_logos(self, frontend_dir: Path, ar_about: dict, en_about: dict, ar_work: dict, en_work: dict) -> dict[str, EntityLogo]:
        collected: dict[str, tuple[str, str, str]] = {}
        for ar_p, en_p in zip(ar_about.get("storyParts", []), en_about.get("storyParts", [])):
            for ar_l, en_l in zip(ar_p.get("logos", []), en_p.get("logos", [])):
                if ar_l.get("logo"):
                    collected[ar_l["logo"]] = (ar_l["name"], en_l["name"], ar_l["logo"])
        for ar_pil, en_pil in zip(ar_work.get("pillars", []), en_work.get("pillars", [])):
            for ar_l, en_l in zip(ar_pil.get("entityLogos", []), en_pil.get("entityLogos", [])):
                if ar_l.get("logo"):
                    collected[ar_l["logo"]] = (ar_l["name"], en_l["name"], ar_l["logo"])

        result: dict[str, EntityLogo] = {}
        for idx, (path_str, (name_ar, name_en, logo_web_path)) in enumerate(collected.items(), start=1):
            slug = Path(logo_web_path).stem.lower()
            obj, _ = EntityLogo.objects.update_or_create(
                slug=slug,
                defaults={"name_ar": name_ar, "name_en": name_en, "order": idx, "is_published": True},
            )
            attach_file_if_missing(obj, "logo", resolve_public_asset(frontend_dir, logo_web_path))
            obj.save()
            result[path_str] = obj
        return result

    def _import_about(self, frontend_dir: Path, ar: dict, en: dict, logos_by_path: dict[str, EntityLogo]) -> None:
        about = AboutPageSettings.objects.first() or AboutPageSettings()
        about.intro_title_ar = ar["introTitle"]
        about.intro_title_en = en["introTitle"]
        about.intro_body_ar = ar["introBody"]
        about.intro_body_en = en["introBody"]
        about.intro_cta_ar = ar["introCta"]
        about.intro_cta_en = en["introCta"]
        attach_file_if_missing(about, "portrait", resolve_public_asset(frontend_dir, ar.get("portrait")))
        about.socials_title_ar = ar["socialsTitle"]
        about.socials_title_en = en["socialsTitle"]
        about.socials_subtitle_ar = ar["socialsSubtitle"]
        about.socials_subtitle_en = en["socialsSubtitle"]

        ar_edu, en_edu = ar["education"], en["education"]
        about.education_title_ar = ar_edu["title"]
        about.education_title_en = en_edu["title"]
        about.education_degree_ar = ar_edu["degree"]
        about.education_degree_en = en_edu["degree"]
        attach_file_if_missing(about, "education_logo", resolve_public_asset(frontend_dir, ar_edu.get("logo")))
        about.education_details_ar = "\n".join(ar_edu.get("details", []))
        about.education_details_en = "\n".join(en_edu.get("details", []))
        about.his_excellency_title_ar = ar_edu["hisExcellencyTitle"]
        about.his_excellency_title_en = en_edu["hisExcellencyTitle"]
        about.his_excellency_name_ar = ar_edu["hisExcellencyName"]
        about.his_excellency_name_en = en_edu["hisExcellencyName"]
        about.save()

        for cat, key in [(EducationPhoto.Category.BUILDING, "buildingPhotos"), (EducationPhoto.Category.CEREMONY, "photos")]:
            for idx, (ar_ph, en_ph) in enumerate(zip(ar_edu.get(key, []), en_edu.get(key, [])), start=1):
                obj, _ = EducationPhoto.objects.update_or_create(
                    about=about,
                    category=cat,
                    order=idx,
                    defaults={"alt_ar": ar_ph["alt"], "alt_en": en_ph["alt"], "is_published": True},
                )
                attach_file_if_missing(obj, "image", resolve_public_asset(frontend_dir, ar_ph.get("src")))
                obj.save()

        en_parts = {p["id"]: p for p in en.get("storyParts", [])}
        for idx, ar_p in enumerate(ar.get("storyParts", []), start=1):
            en_p = en_parts.get(ar_p["id"], ar_p)
            part, _ = StoryPart.objects.update_or_create(
                slug_key=ar_p["id"],
                defaults={
                    "title_ar": ar_p["title"],
                    "title_en": en_p["title"],
                    "text_ar": ar_p["text"],
                    "text_en": en_p["text"],
                    "order": idx,
                    "is_published": True,
                },
            )
            part.logos.set([logos_by_path[l["logo"]] for l in ar_p.get("logos", []) if l.get("logo") in logos_by_path])
            for img_idx, (ar_img, en_img) in enumerate(zip(ar_p.get("images", []), en_p.get("images", [])), start=1):
                s_img, _ = StoryPartImage.objects.update_or_create(
                    story_part=part,
                    order=img_idx,
                    defaults={"alt_ar": ar_img["alt"], "alt_en": en_img["alt"], "is_published": True},
                )
                attach_file_if_missing(s_img, "image", resolve_public_asset(frontend_dir, ar_img.get("src")))
                s_img.save()

    def _import_work(self, frontend_dir: Path, ar: dict, en: dict, logos_by_path: dict[str, EntityLogo]) -> None:
        header = WorkPageSettings.objects.first() or WorkPageSettings()
        header.page_title_ar = ar["pageTitle"]
        header.page_title_en = en["pageTitle"]
        header.page_subtitle_ar = ar["pageSubtitle"]
        header.page_subtitle_en = en["pageSubtitle"]
        header.save()

        en_pillars = {p["slug"]: p for p in en.get("pillars", [])}
        for ar_p in ar.get("pillars", []):
            en_p = en_pillars.get(ar_p["slug"], ar_p)
            pil, _ = ExperiencePillar.objects.update_or_create(
                slug=ar_p["slug"],
                defaults={
                    "title_ar": ar_p["title"],
                    "title_en": en_p["title"],
                    "subtitle_ar": ar_p["subtitle"],
                    "subtitle_en": en_p["subtitle"],
                    "description_ar": ar_p["description"],
                    "description_en": en_p["description"],
                    "route": ar_p["route"],
                    "highlights_ar": "\n".join(ar_p.get("highlights", [])),
                    "highlights_en": "\n".join(en_p.get("highlights", [])),
                    "order": ar_p.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(pil, "cover", resolve_public_asset(frontend_dir, ar_p.get("cover")))
            pil.save()
            pil.entity_logos.set([logos_by_path[l["logo"]] for l in ar_p.get("entityLogos", []) if l.get("logo") in logos_by_path])

        en_secs = {s["slug"]: s for s in en.get("corporateSections", [])}
        for ar_s in ar.get("corporateSections", []):
            en_s = en_secs.get(ar_s["slug"], ar_s)
            sec, _ = CorporateSection.objects.update_or_create(
                slug=ar_s["slug"],
                defaults={
                    "title_ar": ar_s["title"],
                    "title_en": en_s["title"],
                    "summary_ar": ar_s["summary"],
                    "summary_en": en_s["summary"],
                    "has_units": ar_s.get("hasUnits", True),
                    "order": ar_s.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(sec, "cover", resolve_public_asset(frontend_dir, ar_s.get("cover")))
            sec.save()

            units_pairs = list(zip(ar_s.get("units", []), en_s.get("units", [])))
            if ar_s.get("directProject") and en_s.get("directProject"):
                units_pairs.append((ar_s["directProject"], en_s["directProject"]))

            for ar_u, en_u in units_pairs:
                is_direct = ar_u is ar_s.get("directProject")
                unit, _ = ProjectUnit.objects.update_or_create(
                    slug=ar_u["slug"],
                    defaults={
                        "section": sec,
                        "is_direct_project": is_direct,
                        "title_ar": ar_u["title"],
                        "title_en": en_u["title"],
                        "summary_ar": ar_u["summary"],
                        "summary_en": en_u["summary"],
                        "paragraphs_ar": "\n".join(ar_u.get("paragraphs", [])),
                        "paragraphs_en": "\n".join(en_u.get("paragraphs", [])),
                        "order": ar_u.get("order", 0),
                        "is_published": True,
                    },
                )
                attach_file_if_missing(unit, "cover", resolve_public_asset(frontend_dir, ar_u.get("cover")))
                unit.save()

                for g_idx, (ar_g, en_g) in enumerate(zip(ar_u.get("gallery", []), en_u.get("gallery", [])), start=1):
                    g_item, _ = ProjectGalleryItem.objects.update_or_create(
                        project=unit,
                        order=g_idx,
                        defaults={
                            "item_type": ar_g.get("type", "image"),
                            "alt_ar": ar_g["alt"],
                            "alt_en": en_g["alt"],
                            "caption_ar": ar_g.get("caption", ""),
                            "caption_en": en_g.get("caption", ""),
                            "url": ar_g.get("url", ""),
                            "is_published": True,
                        },
                    )
                    attach_file_if_missing(g_item, "image", resolve_public_asset(frontend_dir, ar_g.get("src")))
                    g_item.save()

        en_cards = {c["slug"]: c for c in en.get("mediaProductionCards", [])}
        for ar_c in ar.get("mediaProductionCards", []):
            en_c = en_cards.get(ar_c["slug"], ar_c)
            card, _ = MediaProductionCard.objects.update_or_create(
                slug=ar_c["slug"],
                defaults={
                    "title_ar": ar_c["title"],
                    "title_en": en_c["title"],
                    "description_ar": ar_c["description"],
                    "description_en": en_c["description"],
                    "route": ar_c.get("route", ""),
                    "card_only": ar_c.get("cardOnly", False),
                    "badge_ar": ar_c.get("badge", ""),
                    "badge_en": en_c.get("badge", ""),
                    "order": ar_c.get("order", 0),
                    "is_published": True,
                },
            )
            attach_file_if_missing(card, "cover", resolve_public_asset(frontend_dir, ar_c.get("cover")))
            card.save()

        for idx in range(1, 7):
            rel_path = f"/assets/work/media-events/event-{idx}.webp"
            asset = resolve_public_asset(frontend_dir, rel_path)
            if asset:
                ev, _ = MediaEventPhoto.objects.update_or_create(
                    slug_key=f"event-{idx}",
                    defaults={
                        "alt_ar": f"المحافل الإعلامية — {idx}",
                        "alt_en": f"Media Events — {idx}",
                        "order": idx,
                        "is_published": True,
                    },
                )
                attach_file_if_missing(ev, "image", asset)
                ev.save()
