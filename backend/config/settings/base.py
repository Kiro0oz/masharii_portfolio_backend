"""Base Django settings for the Meshari Alrasheed portfolio backend."""

from pathlib import Path
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, []),
    CORS_ALLOWED_ORIGINS=(list, []),
    SITE_URL=(str, "http://localhost:5173"),
    FRONTEND_DIR=(str, str(BASE_DIR.parent.parent / "masharii_portfolio")),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

SECRET_KEY = env("SECRET_KEY", default="dev-insecure-change-me-in-production")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "tinymce",
    "adminsortable2",
    "axes",
    # Local apps
    "apps.content.apps.ContentConfig",
    "apps.site_content.apps.SiteContentConfig",
    "apps.contact.apps.ContactConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database outside git repository and outside static/media folders
DEFAULT_DB_PATH = BASE_DIR.parent / "data" / "db.sqlite3"
DB_PATH = Path(env("DATABASE_PATH", default=str(DEFAULT_DB_PATH)))
if not DB_PATH.is_absolute():
    DB_PATH = (BASE_DIR / DB_PATH).resolve()
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DB_PATH,
    }
}

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
TIME_ZONE = "Asia/Riyadh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# External site URL for admin "View on site" links and frontend reference
SITE_URL = env("SITE_URL").rstrip("/")
FRONTEND_DIR = Path(env("FRONTEND_DIR")).resolve()

# CORS
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = False

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Meshari Alrasheed Portfolio API",
    "DESCRIPTION": "Bilingual (Arabic/English) portfolio content and contact API.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Login lockout (django-axes)
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # hours
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_VERBOSE = False

# TinyMCE base configuration (per-field RTL/LTR overrides applied in widget attrs)
TINYMCE_DEFAULT_CONFIG = {
    "theme": "silver",
    "height": 340,
    "menubar": False,
    "plugins": "lists link code autoresize",
    "toolbar": (
        "undo redo | formatselect | bold italic underline | "
        "bullist numlist blockquote | link | removeformat | code"
    ),
    "block_formats": "Paragraph=p; Heading 2=h2; Heading 3=h3; Quote=blockquote",
    "relative_urls": False,
    "remove_script_host": False,
    "branding": False,
    "promotion": False,
    "content_style": (
        "body { font-family: 'Segoe UI', Tahoma, Arial, sans-serif; "
        "font-size: 16px; line-height: 1.85; color: #1f1f23; padding: 10px 14px; }"
    ),
}

# Jazzmin admin theme (English LTR dashboard with Arabic RTL form inputs)
JAZZMIN_SETTINGS = {
    "site_title": "Meshari Alrasheed",
    "site_header": "Meshari Alrasheed",
    "site_brand": "",
    "site_logo": "admin/img/logo-dark.png",
    "login_logo": "admin/img/logo-dark.png",
    "site_logo_classes": "brand-logo-img",
    "welcome_sign": "Meshari Alrasheed — Content Studio",
    "copyright": "Meshari Alrasheed",
    "search_model": ["content.Podcast", "content.Article", "content.Book", "content.SharePreview"],
    "topmenu_links": [
        {"name": "Dashboard", "url": "admin:index", "permissions": ["auth.view_user"]},
        {"name": "View Website", "url": SITE_URL, "new_window": True},
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "order_with_respect_to": [
        "content",
        "content.Podcast",
        "content.Article",
        "content.Book",
        "content.SharePreview",
        "site_content",
        "site_content.SiteSettings",
        "site_content.HomeSettings",
        "site_content.AboutPageSettings",
        "site_content.WorkPageSettings",
        "contact",
        "contact.ContactMessage",
        "auth",
    ],
    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-user-shield",
        "content.Podcast": "fas fa-podcast",
        "content.Article": "fas fa-newspaper",
        "content.Book": "fas fa-book-open",
        "content.SharePreview": "fas fa-share-alt",
        "site_content.SiteSettings": "fas fa-sliders-h",
        "site_content.HomeSettings": "fas fa-home",
        "site_content.Stat": "fas fa-chart-bar",
        "site_content.Testimonial": "fas fa-quote-right",
        "site_content.GlasgowReel": "fas fa-video",
        "site_content.MemoryFrame": "fas fa-images",
        "site_content.AboutPageSettings": "fas fa-user-tie",
        "site_content.StoryPart": "fas fa-stream",
        "site_content.WorkPageSettings": "fas fa-briefcase",
        "site_content.ExperiencePillar": "fas fa-layer-group",
        "site_content.CorporateSection": "fas fa-sitemap",
        "site_content.ProjectUnit": "fas fa-folder-open",
        "site_content.MediaProductionCard": "fas fa-photo-video",
        "site_content.MediaEventPhoto": "fas fa-camera-retro",
        "site_content.EntityLogo": "fas fa-building",
        "contact.ContactMessage": "fas fa-envelope-open-text",
    },
    "custom_css": "admin/css/brand.css",
    "show_ui_builder": False,
    "changeform_format": "single",
    "related_modal_active": False,
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-white",
    "accent": "accent-teal",
    "navbar": "navbar-white navbar-light",
    "no_navbar_border": False,
    "navbar_fixed": True,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-light-teal",
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": True,
    "sidebar_nav_compact_style": False,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_flat_style": False,
    "theme": "default",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-outline-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success",
    },
}

# Logging without personal data from contact messages
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}
