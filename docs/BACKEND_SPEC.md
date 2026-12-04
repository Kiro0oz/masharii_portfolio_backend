# Backend spec: Django admin + API for the Meshari Alrasheed portfolio

## 1. Goal
The client manages the website himself from a restyled Django dashboard (the dashboard itself is in English, LTR): add, edit, delete and reorder podcasts (with episodes), blog articles and Shalfa books, and read the messages sent from the "contact me" form. The React frontend reads everything through a JSON API.

Phase 1 content types (requested): Podcast + Episode, Article, Book (Shalfa release), ContactMessage.
Phase 2 (only after the developer asks): Project/section content, Testimonial, Stat, Social links and site settings (WhatsApp, email), Memories photos, Glasgow vlog items, Media-events photos, entity Logos.

## 2. Stack
- Python 3.12, Django 5.2 LTS (pinned; the admin theme below is only known to support Django 5.x), Django REST Framework, django-cors-headers, Pillow, drf-spectacular (OpenAPI schema), nh3 (HTML sanitizing), django-environ. No whitenoise or gunicorn: on PythonAnywhere the platform runs the WSGI app and serves static and media files through its Web tab mappings (section 8b). Use the Python version that PythonAnywhere offers (3.12 if available).
- Database: SQLite (Django's default) in development and production. The database file lives outside the git repository and outside any folder that is served as static or media.
- Admin theme: django-jazzmin (the developer's choice; the package's name is "Jazzmin"). AdminLTE-based. The dashboard interface is English and left-to-right, so the theme's lack of RTL support does not matter for the layout. What must work is typing and reading Arabic inside the Arabic fields (see section 5). If that cannot be made correct with small CSS and widget settings, stop and report; the fallback candidate is django-unfold. Do not switch without the developer's approval.
- Rich text for article bodies: pick an editor that can be set per field to RTL (Arabic body) and LTR (English body) and outputs HTML that we sanitize (evaluate django-ckeditor-5 and django-tinymce; report the choice with the reason).
- Image sorting in admin: a drag-and-drop ordering package compatible with the theme (evaluate django-admin-sortable2); fall back to a numeric `order` field.

## 3. Layout
```
backend/
  manage.py
  config/ settings/{base,dev,prod}.py, urls.py, wsgi.py
  apps/
    content/   models, admin, serializers, views, urls, validators, tests
    contact/   models, admin, serializers, views, throttles, tests
  templates/admin/        overrides (dashboard index, branding)
  static/admin/css/brand.css
  requirements/{base,dev,prod}.txt
  .env.example
```

## 4. Models (phase 1)
Common to Podcast, Episode, Article, Book: `created_at`, `updated_at`, `is_published` (default True), `order` (int, default 0).

**Bilingual rule (decided by the developer):** every item created through the dashboard must have an Arabic part and an English part. All `_ar` and `_en` content fields below are REQUIRED (`blank=False`), enforced in the model `clean()`, in the admin form and in the tests, with a clear error such as "Arabic and English are both required: please fill the English title." A published item can never have an empty language. The only exceptions are the fields marked optional, and for those both languages are filled or both are empty.

- **Podcast**: `slug` (unique, unicode allowed), `name_ar`, `name_en`, `description_ar`, `description_en` (shown when the logo is tapped), `logo`, `company_logo` (optional), `director_photo` (optional), `status` (live | soon: "soon" shows the "قريبًا" label).
- **Episode**: `podcast` (FK), `title_ar`/`title_en` (optional as a pair: both filled or both empty), `youtube_url` (input) and `youtube_id` (extracted and validated on save; accept youtu.be, youtube.com/watch and /shorts forms), `cover` (optional), unique together with podcast. Edited inline inside Podcast.
- **Article**: `slug`, `title_ar`, `title_en`, `excerpt_ar`, `excerpt_en`, `body_ar`, `body_en` (sanitized HTML), `cover`, `published_at`, computed `reading_minutes`. Both languages are required, so the API never returns an empty language for an article.
- **Book** (Shalfa release): `title_ar`, `title_en`, `cover`, `spine`, `url` (opens on click), `published_at`.
- **ContactMessage**: `name`, `phone`, `message` (the form's "موضوع الرسالة" text), `status` (new | read | replied | archived), `internal_note`, `created_at`. Match the exact fields of the frontend form (slide 36: name, mobile, subject); if the frontend form changes, change this too. Do not store IP addresses or user agents.

Validation: images are JPG/PNG/WebP up to 8 MB, with a minimum size per field (the sizes come from `docs/IMAGE_SPECS.md` if present); strip EXIF; reject anything else. Slugs are unique per model.

## 5. Admin and dashboard
- Sidebar groups: "المحتوى / Content" (Podcasts, Articles, Shalfa books) and "الرسائل / Inbox" (Contact messages).
- Bilingual forms: two clearly separated blocks or tabs, "Arabic (العربية)" and "English", on every model, each showing a red "required" marker. Arabic inputs and Arabic editor areas use `dir="rtl"`, right-aligned text and an Arabic-capable font; English ones are LTR. Saving is blocked until both blocks are complete. Plain-language English help texts.
- List screens: thumbnail, title, published toggle, status filter, search; bulk actions publish/unpublish; drag ordering where sensible; "view on site" link.
- Podcast form: episodes inline (add, remove, reorder), YouTube link field with live validation message.
- Contact messages: cannot be added in the admin; unread are visually highlighted and counted (badge or counter in the menu or dashboard), opening a message marks it read, status and internal note editable, buttons to reply by email (`mailto:`) and WhatsApp (`https://wa.me/<digits>`), bulk "mark as read/unread/archived", CSV export, delete allowed.
- Dashboard home: cards for published podcasts, articles and books and for unread messages, plus the 5 latest messages. Implement with a template override of the index page and a small context function.
- Look: white background, primary #469291, secondary #e4181a, site title "Meshari Alrasheed" with the client's Arabic logo from `assets-source/`, brand CSS in `static/admin/css/brand.css`. The admin language is English and the layout is LTR (`LANGUAGE_CODE="en"`); the Arabic fields are the only RTL parts.
- Access: admin served at `/manage/` (not `/admin/`). The client is a superuser. Also create a limited "Editors" group (content CRUD, messages view/change/delete) for a possible assistant.
- Login protection: django-axes or equivalent lockout; strong password validators. Optional two-factor login: propose, do not add without approval.

## 6. API (`/api/v1/`, JSON)
Public, read-only, no authentication, only `is_published=True` items, ordered by `order` then `-published_at`/`-created_at`:
- `GET /podcasts/` list (slug, names, logo, company_logo, status, episode_count). `GET /podcasts/{slug}/` detail with episodes (youtube_id, cover, titles).
- All content endpoints return both languages for every text field, never null.
- `GET /articles/` paginated (slug, titles, excerpts, cover, published_at, reading_minutes). `GET /articles/{slug}/` full body plus `related` (up to 3 other published articles).
- `GET /books/` (titles, cover, spine, url, published_at).
- `POST /contact/` body `{name, phone, message, website}`; `website` is a honeypot that must be empty. Validate lengths (name 2–80, phone 6–20 digits with optional +, message 5–2000), strip HTML, throttle 5 per hour per IP, return `201 {"ok": true}` or `400 {errors}`. On success: store the message. Nothing is sent by email: the dashboard is the only place the messages appear (decided by the developer).
- `GET /health/` for monitoring.
- Field names are flat and match the frontend data model: `title_ar`, `title_en`, ... Image fields are absolute URLs. GET responses send `Cache-Control: public, max-age=60`.
- OpenAPI schema at `/api/schema/` and docs at `/api/docs/` in development only. The frontend generates TypeScript types from it.
- CORS: only origins listed in `CORS_ALLOWED_ORIGINS`. No session or CSRF on the public API; no authentication classes on these views.

## 7. Connecting the frontend (phase B4)
- `src/lib/content.ts` keeps the same function signatures; podcasts, articles and books switch from JSON to the API. Base URL from `VITE_API_BASE_URL`. Other sections stay on JSON until phase 2.
- Loading, empty and error states in both languages; no layout shift.
- The contact form posts to `/contact/`, shows success and error messages in AR/EN, includes the hidden honeypot, and disables the button while sending.
- Add a management command `import_frontend_content` that loads the current podcasts, three articles and Shalfa books from `src/content` and `assets-source` into the database, so the client starts with the existing content in the dashboard. It must be safe to run twice (idempotent).

## 8. Security and operations
- Environment variables for `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (only if the frontend is on another domain). Provide `.env.example`; never commit `.env`.
- Production: `DEBUG=False`, secure and HttpOnly cookies, HSTS, `SECURE_SSL_REDIRECT`, static and media files served by the PythonAnywhere static-files mappings, not by Django.
- Sanitize article HTML on save with an allow-list (no scripts, iframes only for YouTube if needed).
- Backups: SQLite is a single file, so backups matter. Use `sqlite3 db.sqlite3 ".backup <file>"` (or Django's `dumpdata`) and a copy of the media folder. Document the commands. Automated scheduled tasks may need a paid PythonAnywhere plan: document the manual download procedure as well.
- Logging to console/file without personal data from messages.
- Write `backend/README.md` with setup, create-superuser, seed, run, test, deploy steps.

## 8b. Hosting: PythonAnywhere
Facts checked in December 2026 (re-check at help.pythonanywhere.com before deploying, plans change):
- A free account hosts one WSGI web app (Django works), on a `username.pythonanywhere.com` address; since January 2026 new free accounts do not get scheduled tasks or MySQL, and an unused free web app expires after 1 month unless it is extended. Custom domains are a paid-plan feature (the base paid tier is about 10 USD per month). A client's production site should therefore run on a paid plan with the custom domain, or the developer must accept the expiry and no-backup-task risks of a free account.
- No email is sent by this project, so the free-account outbound internet restrictions do not matter for the backend.
- Deployment steps to document in `backend/README.md`: create a web app (manual configuration, WSGI), clone the repo in a Bash console, create a virtualenv matching the web app's Python version, install `requirements/prod.txt`, create the environment file and load it from the WSGI file, set `ALLOWED_HOSTS`, run `migrate` and `collectstatic`, create the superuser, add static mappings `/static/` to `STATIC_ROOT` and `/media/` to `MEDIA_ROOT`, force HTTPS in the Web tab, reload.
- One web app only (free) or one web app on the custom domain (Developer plan): the simplest layout is that Django serves the built React app too, on one domain: a catch-all view returns the SPA's `index.html` for every path that does not start with `/api/`, `/manage/`, `/static/` or `/media/`. No CORS is needed in that layout. If the frontend is hosted elsewhere (for example a static host), set `CORS_ALLOWED_ORIGINS` to its origin. Ask the developer which layout before building B4/B5.

## 9. Tests (required)
Models and validators (YouTube id extraction, slug uniqueness, image validation, the bilingual rule: saving with a missing Arabic or English field fails in the model, in the admin form and when published); API (list/detail, unpublished hidden, related articles, contact success, validation errors, honeypot, throttling); admin smoke tests (each changelist and change form loads in Arabic, permissions for the Editors group); the import command (idempotent).

## 10. Open questions for the developer or client
1. (Answered) The admin is English; every item needs Arabic and English.
2. (Answered) Hosting: PythonAnywhere. Database: SQLite. Still open: free or paid plan and the custom domain, and whether Django serves the React build (one domain) or the frontend is hosted elsewhere.
3. (Answered) No emails are sent; messages live in the dashboard only.
4. Rich text editor choice after the Arabic-fields test.
5. Does the client need drafts/scheduled publishing, or is the published toggle enough?
6. When to start phase 2 content types.
7. Jazzmin vs Unfold if the Arabic-fields test fails.
