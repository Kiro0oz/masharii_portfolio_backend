# Meshari Alrasheed Portfolio — Django Backend

Bilingual (Arabic RTL / English LTR) Django 5.2 LTS + Django REST Framework backend and Jazzmin Content Studio for the Meshari Alrasheed portfolio.

---

## 1. Local Setup

```powershell
# From the backend/ directory
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements\dev.txt

# Environment variables
copy .env.example .env

# Run migrations and create the "Editors" permission group
python manage.py migrate

# Create your superuser account
python manage.py createsuperuser

# Import existing podcasts, articles, and Shalfa books from the React frontend
python manage.py import_frontend_content

# Start the development server
python manage.py runserver
```

Useful local URLs:
- Admin Content Studio: `http://127.0.0.1:8000/manage/`
- Public API root: `http://127.0.0.1:8000/api/v1/`
- Health check: `http://127.0.0.1:8000/api/v1/health/`
- OpenAPI Schema (dev only): `http://127.0.0.1:8000/api/schema/`
- Swagger UI (dev only): `http://127.0.0.1:8000/api/docs/`

---

## 2. Running Tests

```powershell
python manage.py test
```

---

## 3. API Endpoints (`/api/v1/`)

All `GET` endpoints are public, read-only, return `Cache-Control: public, max-age=60`, hide unpublished items (`is_published=False`), and return flat bilingual fields (`title_ar`, `title_en`, ...) with absolute image/file URLs:

- `GET /api/v1/podcasts/` — Published podcasts ordered by `order`, `-created_at`
- `GET /api/v1/podcasts/{slug}/` — Podcast detail with published episodes
- `GET /api/v1/articles/` — Paginated published articles
- `GET /api/v1/articles/{slug}/` — Article detail with sanitized HTML (`body_ar`, `body_en`) + up to 3 `related` articles
- `GET /api/v1/books/` — Published Shalfa releases
- `POST /api/v1/contact/` — Stores a contact message (`{name, phone, subject, message, website}` where `website` is an empty honeypot; throttled 5/hour per IP; no outbound email)
- `GET /api/v1/health/` — Service and database health check

---

## 4. SQLite Backups

Because SQLite stores the entire database in a single file (`../data/db.sqlite3` by default, outside the git repo and outside `/static/` and `/media/`), back up both the SQLite file and the `media/` folder:

```bash
# Safe online SQLite snapshot (recommended)
sqlite3 /path/to/data/db.sqlite3 ".backup /path/to/backups/db-$(date +%F).sqlite3"

# Or Django JSON fixture backup
python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission -o backups/data-$(date +%F).json

# Archive uploaded media files
tar -czf backups/media-$(date +%F).tar.gz -C /path/to/backend media
```

### Manual Backup Download (PythonAnywhere Free / No Scheduled Tasks)
On PythonAnywhere plans without scheduled tasks:
1. Open a **Bash console** and run the `sqlite3 ... ".backup ..."` and `tar -czf ...` commands above.
2. Open the **Files** tab in PythonAnywhere, navigate to your `backups/` folder, and click the download icon for both the `.sqlite3` snapshot and `.tar.gz` media archive.

---

## 5. Deploying to PythonAnywhere

1. **Create Web App**: In the **Web** tab, click **Add a new web app** -> **Manual configuration** -> **Python 3.12**.
2. **Clone & Virtualenv** (in a PythonAnywhere **Bash console**):
   ```bash
   git clone <your-repo-url> ~/portfolio
   cd ~/portfolio/backend
   python3.12 -m venv ~/.virtualenvs/portfolio
   source ~/.virtualenvs/portfolio/bin/activate
   pip install -r requirements/prod.txt
   ```
3. **Configure `.env`**:
   ```ini
   DJANGO_SETTINGS_MODULE=config.settings.prod
   SECRET_KEY=<generate-a-long-50+-char-random-secret>
   DEBUG=False
   ALLOWED_HOSTS=yourusername.pythonanywhere.com,yourdomain.com
   CORS_ALLOWED_ORIGINS=https://yourdomain.com
   DATABASE_PATH=/home/yourusername/data/db.sqlite3
   SITE_URL=https://yourdomain.com
   ```
4. **Migrate, Collect Static, Seed**:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```
5. **Configure WSGI file** (in the **Web** tab, click the WSGI configuration file link):
   ```python
   import os
   import sys
   from pathlib import Path

   project_backend = Path("/home/yourusername/portfolio/backend")
   sys.path.insert(0, str(project_backend))

   import environ
   environ.Env.read_env(project_backend / ".env")
   os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
6. **Static & Media Mappings** (in the **Web** tab -> **Static files**):
   - URL: `/static/` -> Directory: `/home/yourusername/portfolio/backend/staticfiles`
   - URL: `/media/` -> Directory: `/home/yourusername/portfolio/backend/media`
7. **Security & Reload**:
   - Set **Force HTTPS** to **Enabled** in the Web tab.
   - Click **Reload** on the web app.

> **Single-domain vs Separate Frontend Hosting**:
> - If the React app is hosted on a separate static host (Netlify/Vercel/Cloudflare Pages), set `CORS_ALLOWED_ORIGINS` in `.env` to that host's exact `https://` origin and set `VITE_API_BASE_URL=https://api.yourdomain.com` when building the frontend.
> - If serving both from one PythonAnywhere web app, build the React app and configure a catch-all view/mapping for non-`/api/`, `/manage/`, `/static/`, `/media/` paths to serve `dist/index.html` (no CORS needed).

---

## 6. دليل الاستخدام السريع للوحة التحكم (للمحتوى العربي والإنجليزي)

مرحبًا بك في لوحة إدارة موقع **مشاري الرشيد** (`/manage/`).

### القاعدة الأساسية: المحتوى الثنائي (عربي + إنجليزي)
- كل عنصر تنشئه في اللوحة (بودكاست، مقال، أو إصدار شلفا) يجب أن يحتوي على **النص العربي والنص الإنجليزي معًا**.
- الحقول المطلوبة مميزة بعلامة حمراء (`REQUIRED`). لن يتم حفظ العنصر إذا تُرك أحد اللغتين فارغًا.
- حقول اللغة العربية تكتب تلقائيًا من اليمين إلى اليسار (`RTL`)، وحقول الإنجليزية من اليسار إلى اليمين (`LTR`).

### ١. إضافة بودكاست جديد مع حلقاته
1. من القائمة الجانبية اختر **Content -> Podcasts** ثم اضغط **Add Podcast**.
2. املأ قسم **Arabic (العربية)** (العنوان والوصف، واسم الشركة إن وُجد).
3. املأ قسم **English** المقابل له.
4. في قسم **Media & Publishing**: اختر `Slug` فريدًا بالإنجليزية، ارفع شعار البودكاست، واختر الحالة (`Live` أو `Coming Soon (قريبًا)`).
5. في أسفل الصفحة ضمن **Episodes**: اضغط **Add another Episode**، الصق رابط اليوتيوب (`youtube.com/watch?v=...` أو `youtu.be/...` أو `/shorts/...`) وسيتم التحقق من معرف الفيديو تلقائيًا. يمكنك سحب الحلقات لترتيبها.
6. اضغط **Save**.

### ٢. كتابة ونشر مقال جديد
1. من القائمة الجانبية اختر **Content -> Articles** ثم اضغط **Add Article**.
2. اكتب العنوان والملخص والمحتوى الكامل في قسم **Arabic (العربية)** (محرر من اليمين لليسار).
3. اكتب الترجمة والمحتوى الإنجليزي في قسم **English** (محرر من اليسار لليمين).
4. ارفع صورة الغلاف وحدد تاريخ النشر، ثم اضغط **Save** (يُحسب وقت القراءة تلقائيًا).

### ٣. إضافة إصدار «شَلْفَـا» (كتاب)
1. من القائمة الجانبية اختر **Content -> Shalfa Books** ثم اضغط **Add Shalfa Book**.
2. اكتب العنوان والوصف المختصر بالعربية والإنجليزية.
3. ارفع صورة الغلاف وملف الـ **PDF** (أو ضع رابطًا خارجيًا)، ثم اضغط **Save**.

### ٤. متابعة رسائل الزوار (Inbox)
1. أي رسالة تُرسل من نموذج «تواصل معنا» في الموقع تظهر فورًا في **Inbox -> Contact Messages** مع شارة حمراء (`NEW`) وعدّاد في أعلى اللوحة.
2. بمجرد فتح الرسالة تتحول حالتها إلى **Read**، ويمكنك الرد مباشرة بزر **Reply via WhatsApp** أو **Reply via Email**، وتدوين ملاحظاتك الخاصة في حقل **Internal note**.
