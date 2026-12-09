"""Validators and sanitizers for content and contact models."""

from __future__ import annotations

import html
import io
import math
import re
from urllib.parse import parse_qs, urlparse

import nh3
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 8 * 1024 * 1024  # 8 MB
MAX_PDF_BYTES = 25 * 1024 * 1024  # 25 MB
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

ALLOWED_ARTICLE_TAGS = {
    "p",
    "br",
    "h2",
    "h3",
    "h4",
    "strong",
    "b",
    "em",
    "i",
    "u",
    "blockquote",
    "ul",
    "ol",
    "li",
    "a",
    "hr",
    "span",
    "div",
}

ALLOWED_ARTICLE_ATTRIBUTES = {
    "a": {"href", "title", "target"},
    "p": {"dir"},
    "div": {"dir"},
    "span": {"dir"},
    "blockquote": {"dir"},
    "h2": {"dir"},
    "h3": {"dir"},
    "h4": {"dir"},
    "ul": {"dir"},
    "ol": {"dir"},
    "li": {"dir"},
}


def sanitize_article_html(raw_html: str) -> str:
    """Sanitize article HTML using an explicit allow-list (no scripts or unsafe tags)."""
    if not raw_html:
        return ""
    return nh3.clean(
        raw_html,
        tags=ALLOWED_ARTICLE_TAGS,
        attributes=ALLOWED_ARTICLE_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer",
    ).strip()


def strip_html_text(raw_html: str) -> str:
    """Return plain text stripped of HTML tags and entities."""
    if not raw_html:
        return ""
    plain = nh3.clean(raw_html, tags=set())
    return html.unescape(plain).replace("\xa0", " ").strip()


def compute_reading_minutes(body_ar: str, body_en: str) -> int:
    """Compute estimated reading minutes from the longer of Arabic or English plain text."""
    words_ar = len(strip_html_text(body_ar).split())
    words_en = len(strip_html_text(body_en).split())
    word_count = max(words_ar, words_en)
    if word_count == 0:
        return 1
    return max(1, math.ceil(word_count / 180))


def validate_image_file(
    file_obj,
    *,
    min_width: int = 64,
    min_height: int = 64,
    max_bytes: int = MAX_IMAGE_BYTES,
) -> None:
    """Validate that an uploaded image is JPG/PNG/WebP, <= 8 MB, and meets minimum dimensions."""
    if not file_obj:
        return

    size = getattr(file_obj, "size", None)
    if size is not None and size > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(f"Image file is too large ({size} bytes). Maximum allowed size is {max_mb} MB.")

    pos = None
    try:
        pos = file_obj.tell()
    except Exception:
        pos = None

    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        with Image.open(file_obj) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError(
                    f"Unsupported image format '{fmt or 'unknown'}'. Allowed formats are JPG, PNG, and WebP."
                )
            width, height = img.size
            if width < min_width or height < min_height:
                raise ValidationError(
                    f"Image dimensions ({width}x{height}) are too small. Minimum size is {min_width}x{min_height}px."
                )
            img.verify()
    except ValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("Invalid or corrupted image file. Upload a valid JPG, PNG, or WebP image.") from exc
    finally:
        if pos is not None and hasattr(file_obj, "seek"):
            try:
                file_obj.seek(pos)
            except Exception:
                pass


def strip_exif_from_image_field(image_field) -> None:
    """Re-encode an image field in memory without EXIF metadata."""
    if not image_field or getattr(image_field, "_committed", True):
        return

    file_obj = image_field.file
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)

    with Image.open(file_obj) as img:
        fmt = (img.format or "WEBP").upper()
        if fmt not in ALLOWED_IMAGE_FORMATS:
            fmt = "PNG"
        transposed = ImageOps.exif_transpose(img)
        if fmt == "JPEG" and transposed.mode in ("RGBA", "LA", "P"):
            transposed = transposed.convert("RGB")
        output = io.BytesIO()
        save_kwargs: dict = {}
        if fmt == "JPEG":
            save_kwargs["quality"] = 90
            save_kwargs["optimize"] = True
        elif fmt == "WEBP":
            save_kwargs["quality"] = 90
        elif fmt == "PNG":
            save_kwargs["optimize"] = True
        transposed.save(output, format=fmt, **save_kwargs)

    output.seek(0)
    filename = image_field.name.split("/")[-1].split("\\")[-1]
    image_field.save(filename, ContentFile(output.read()), save=False)


def validate_pdf_file(file_obj, *, max_bytes: int = MAX_PDF_BYTES) -> None:
    """Validate that an uploaded release file is a genuine PDF within size limit."""
    if not file_obj:
        return

    size = getattr(file_obj, "size", None)
    if size is not None and size > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise ValidationError(f"PDF file is too large. Maximum allowed size is {max_mb} MB.")

    name = (getattr(file_obj, "name", "") or "").lower()
    if name and not name.endswith(".pdf"):
        raise ValidationError("Uploaded document must have a .pdf extension.")

    pos = None
    try:
        pos = file_obj.tell()
    except Exception:
        pos = None

    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        header = file_obj.read(5)
        if header != b"%PDF-":
            raise ValidationError("Uploaded file is not a valid PDF document.")
    finally:
        if pos is not None and hasattr(file_obj, "seek"):
            try:
                file_obj.seek(pos)
            except Exception:
                pass


def extract_youtube_id(url: str) -> str:
    """Extract and validate a YouTube video ID from youtu.be, /watch, /shorts, or /embed URLs."""
    if not url or not url.strip():
        return ""

    raw = url.strip()
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]

    video_id = ""
    if host == "youtu.be":
        parts = [p for p in parsed.path.split("/") if p]
        if parts:
            video_id = parts[0]
    elif host in {"youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        parts = [p for p in parsed.path.split("/") if p]
        if parsed.path == "/watch":
            qs = parse_qs(parsed.query)
            video_id = (qs.get("v") or [""])[0]
        elif len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            video_id = parts[1]
    else:
        raise ValidationError(
            "Enter a valid YouTube link (youtube.com/watch?v=..., youtu.be/..., or youtube.com/shorts/...)."
        )

    if not YOUTUBE_ID_RE.match(video_id):
        raise ValidationError(
            "Could not extract a valid 11-character YouTube video ID from this link."
        )
    return video_id


def validate_bilingual_pair(
    ar_value: str | None,
    en_value: str | None,
    *,
    field_label: str,
    ar_field: str,
    en_field: str,
    required: bool = True,
    is_html: bool = False,
) -> dict[str, str]:
    """Validate that Arabic and English fields obey the bilingual completeness rule."""
    ar_clean = strip_html_text(ar_value or "") if is_html else (ar_value or "").strip()
    en_clean = strip_html_text(en_value or "") if is_html else (en_value or "").strip()

    errors: dict[str, str] = {}
    if required:
        if not ar_clean:
            errors[ar_field] = (
                f"Arabic and English are both required: please fill the Arabic {field_label}."
            )
        if not en_clean:
            errors[en_field] = (
                f"Arabic and English are both required: please fill the English {field_label}."
            )
    else:
        if bool(ar_clean) != bool(en_clean):
            if not ar_clean:
                errors[ar_field] = (
                    f"Arabic and English {field_label} must either both be filled or both be left blank."
                )
            else:
                errors[en_field] = (
                    f"Arabic and English {field_label} must either both be filled or both be left blank."
                )
    return errors


def validate_logo_or_svg_file(file_obj) -> None:
    """Validate JPG/PNG/WebP via Pillow or safe SVG (<svg without <script)."""
    if not file_obj:
        return
    name = (getattr(file_obj, "name", "") or "").lower()
    if name.endswith(".svg"):
        size = getattr(file_obj, "size", None)
        if size is not None and size > MAX_IMAGE_BYTES:
            raise ValidationError("SVG file is too large (max 8 MB).")
        pos = None
        try:
            pos = file_obj.tell()
        except Exception:
            pos = None
        try:
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)
            raw = file_obj.read().decode("utf-8", errors="ignore")
            lower = raw.lower()
            if "<svg" not in lower or "<script" in lower or "javascript:" in lower:
                raise ValidationError("Invalid or unsafe SVG file.")
        finally:
            if pos is not None and hasattr(file_obj, "seek"):
                try:
                    file_obj.seek(pos)
                except Exception:
                    pass
        return
    validate_image_file(file_obj, min_width=16, min_height=16)
