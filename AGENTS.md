# Project: Meshari Alrasheed (مشاري الرشيد) — bilingual personal portfolio

Read this file fully before every task. Read `docs/SITE_SPEC.md` for the page you are touching.

## What we are building
A professional, simple portfolio website for a Saudi communications/media professional. Arabic is the primary language (RTL), English is the second (LTR). The client's design reference is the Framer template "Michael Hurley": https://michaelhurley.framer.website/ (marketplace page: https://www.framer.com/marketplace/templates/michael-hurley/). The client's content and structure come from a 36-slide PowerPoint that is already split up in `docs/reference/`.

## Source-of-truth order (when two sources disagree, the higher one wins)
1. `docs/reference/client-comments.md` — the client's own comments on each slide. Never contradict these.
2. `docs/reference/slides/slide-NN.jpg` + `docs/reference/slide-text.md` — what each slide shows and says. Look at the slide image before building anything from that slide.
3. `docs/SITE_SPEC.md` — sitemap and per-section behavior.
4. The Michael Hurley site — keep its design language 100% (layout, spacing, type scale, grid, hover behavior, section order). Open it in the browser and study it; do not guess from memory. Do not copy its text or images. The brand colors and the client's content replace the template's.

If something is unclear or missing, DO NOT invent it. Write it to `docs/OPEN_QUESTIONS.md` (slide number, what is unclear, what you did meanwhile) and use a clearly marked placeholder.

## Stack (frontend first; the Django backend is specified in docs/BACKEND_SPEC.md)
- React + TypeScript + Vite, react-router, react-i18next, Motion (framer-motion) for animation, Tailwind CSS with tokens in CSS variables.
- Content lives in `src/content/{ar,en}/*.json` (and `articles/*.md`), never hard-coded in components. All content access goes through `src/lib/content.ts`, which returns promises, so it can later be swapped for the Django REST API without touching components.
- Folder layout: `src/app`, `src/i18n`, `src/pages`, `src/sections`, `src/components`, `src/animations`, `src/content`, `src/styles`, `src/lib`. Images in `public/assets/<area>/` (see `docs/SITE_SPEC.md` section 5).

## Brand tokens (do not add other brand colors)
- Primary `#469291`, secondary `#e4181a`, page background white `#ffffff`. Use neutrals for text and borders.
- Where the deck says "each color like the identity codes" (stats card), use only these two plus neutrals.
- Fonts: the client sent the font files (Daken001 Heavy/Black, RoshanAL Medium, Helvetica World). Follow `docs/FONTS.md` for roles, inventory, licensing check and loading. Never hard-code font names outside `tokens.css`; use the CSS variables `--font-ar-display`, `--font-ar-body`, `--font-ar-accent`, `--font-en`.

## Bilingual / RTL rules
- Set `<html lang dir>` from the active language. Arabic default. Language switcher in the header; keep the current route when switching.
- Use CSS logical properties (`margin-inline-start`, `padding-inline`, `inset-inline-*`, `text-align: start`) everywhere. No `left/right` for layout. Mirror directional icons and animation directions in RTL.
- English text is machine-translated from Arabic by an AI. Mark every machine-translated file/key with `"_machine_translated": true` so the client can review it. Never change the Arabic source text, including its spelling (the client reviews it separately). Keep proper nouns as the client writes them.

## Animation rules
- Light and smooth, never flashy. Respect `prefers-reduced-motion`. Animate only `transform` and `opacity`.
- Required (from the client): a soft intro animation at the start of the site (slide 1); images are grayscale and turn to their original colors on hover (slide 8 cards, also used on pillar and unit cards); click on a card opens its inner sections/page with a short transition (slides 8, 9, 16); tapping a podcast logo shows its description (slides 29, 31).
- On touch devices there is no hover: the color reveal triggers when the card enters the viewport center.

## Quality bar for every change
- Check desktop (1440), tablet (820) and mobile (390), in Arabic and English.
- Compare against the matching slide image and the Michael Hurley site by taking screenshots, and say what differs.
- Update `docs/TRACEABILITY.md` (status + one-line note) for every slide you touched.
- Accessible: alt text in both languages, visible focus, semantic headings, sufficient contrast with the brand colors.
- Lazy-load images, give them width/height, and use modern formats where the source allows. Embedded videos/tweets load on interaction.

## Do not
- Do not rename, delete or overwrite anything under `docs/reference/` or `assets-source/`.
- Do not add sections that are not in the spec (FAQ, newsletter, upcoming events were removed by the client).
- Do not use placeholder lorem ipsum in Arabic or English; use the real text or an obvious `TODO` marker plus an OPEN_QUESTIONS entry.

## Backend rules (Django, in `backend/`)
- Read `docs/BACKEND_SPEC.md` before any backend task. Stack: Python 3.12, Django 5.2 LTS, Django REST Framework, SQLite (Django's default database) in development and production, hosted on PythonAnywhere, django-jazzmin for the admin theme (fallback only if the Arabic-fields test in phase B2 fails and the developer agrees).
- The client edits content only through the admin dashboard. No content is hard-coded in views or templates.
- Public API is read-only except `POST /api/v1/contact/`. Never expose contact messages, unpublished items, users or admin data through the API.
- The website sends no emails at all (decided by the developer). Contact messages are read only in the dashboard.
- Secrets only in environment variables (`.env`, never committed). `DEBUG=False` in production. CORS limited to the site's origins.
- API field names mirror the frontend data model in `docs/SITE_SPEC.md` section 7 (`title_ar`, `title_en`, ...). Do not rename them without updating both sides.
- Every model, admin class and API view gets tests. Run the full test suite before reporting a task done.
- The admin dashboard is in English (LTR). Labels and `help_text` are short, plain English for a non-technical user.
- Bilingual rule: every podcast, article and book must have both an Arabic part and an English part. Required fields in the model, the admin form, the API tests and the import command. Arabic fields are RTL, English fields are LTR.
