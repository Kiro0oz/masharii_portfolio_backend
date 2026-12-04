# Prompts for Antigravity: Django backend

Keep AGENTS.md at the repo root. Paste one prompt at a time in Planning mode. Review the plan, run the tests yourself, commit after each phase.

## Phase B0: plan only

Read AGENTS.md and docs/BACKEND_SPEC.md. Do not write code. Inspect the frontend (src/content, src/lib/content.ts, the contact form component) and produce docs/BACKEND_PLAN.md with: the exact field list for each model matched to the frontend data and the contact form, the API response shapes, the migration plan from the JSON content, the list of packages you intend to use with versions that work together (Django 5.2 LTS and django-jazzmin), the answers you need from me (spec section 10; decided so far: English admin, bilingual rule, PythonAnywhere, SQLite, no emails), and a step-by-step plan for B1 to B5. Stop and wait for my approval.

## Phase B1: project, models, plain admin

Create backend/ with the layout from the spec, settings split (base/dev/prod) using environment variables, the apps content and contact, the models and validators for Podcast, Episode, Article, Book and ContactMessage, migrations, and a usable admin (Arabic and English blocks that are both required, with the validation in the model, the form and tests; inlines, list screens, filters, bulk actions, messages screen as described) with the default theme for now. Add tests for models, validators and the admin pages. Report test results.

## Phase B2: Jazzmin theme, Arabic-field test and dashboard

Install django-jazzmin and style the admin per the spec: brand colors (#469291 primary, #e4181a secondary, white background), site title and logo, the admin in English (LTR). First test the Arabic fields: typing Arabic in text inputs, text areas and the rich text editor must be RTL, right-aligned, with correct cursor and punctuation, while English fields stay LTR. Check every screen (login, dashboard, list, change form with inlines, messages) with screenshots at desktop and mobile. Fix issues with small CSS in static/admin/css/brand.css. If something cannot be fixed cleanly, stop and report with screenshots instead of switching themes. Then build the dashboard home (summary cards, unread messages count, 5 latest messages) and the unread badge. Move the admin to /manage/ and add login lockout.

## Phase B3: API

Build the API from spec section 6 with DRF: serializers, views, URLs under /api/v1/, pagination, CORS, caching headers, throttling and the honeypot on the contact endpoint (the message is only stored; no email is sent anywhere), the health endpoint, and the OpenAPI schema (development only). Write API tests for every endpoint and the cases listed in the spec. Show me example responses.

## Phase B4: import the current content and connect the frontend

Write the idempotent management command import_frontend_content. Then switch src/lib/content.ts for podcasts, articles and books to the API using VITE_API_BASE_URL, generate TypeScript types from the OpenAPI schema, add loading/empty/error states in Arabic and English, and connect the contact form (honeypot, success and error messages, disabled button while sending). Verify end to end: create, edit and delete a podcast, an article and a book in the dashboard and see the change on the site; send a contact message and see it in the dashboard with the unread badge. Take screenshots.

## Phase B5: hardening and deployment notes

Review the spec's security and operations checklist item by item and fix gaps (production settings, cookies, HSTS, upload validation, HTML sanitizing, backups). Write backend/README.md with setup, seed, test and deploy steps for PythonAnywhere (spec section 8b: static and media mappings, WSGI environment file, SQLite backup commands, the layout I choose for serving the React build; ask me which), and a short Arabic guide for the client: how to add a podcast with episodes, publish an article, add a Shalfa book and read messages, with a screenshot for each step. Explain the bilingual rule: every item needs both its Arabic and English parts before it can be saved.
