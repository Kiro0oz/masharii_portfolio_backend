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

        self.stdout.write(
            self.style.SUCCESS(
                f"Import complete: {counts['podcasts']} podcasts, "
                f"{counts['articles']} articles, {counts['books']} Shalfa books."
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
