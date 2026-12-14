"""
Django settings for timesheet_project.

See https://docs.djangoproject.com/en/6.1/topics/settings/
and https://docs.djangoproject.com/en/6.1/ref/settings/
"""

# python -m timesheet_project.settings

import os

from . import config

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/

# Secret values and DEBUG come from config (environment / required .env file).
DEBUG = config.DEBUG
SECRET_KEY = config.SECRET_KEY
ALLOWED_HOSTS = config.ALLOWED_HOSTS
ENV = config.ENV
TIMESHEET_HOLIDAYS_COUNTRY = config.HOLIDAYS_COUNTRY
TIMESHEET_HOLIDAYS_SUBDIVISION = config.HOLIDAYS_SUBDIVISION
TIMESHEET_DEFAULT_DAILY_HOURS = config.DEFAULT_DAILY_HOURS
TIMESHEET_MAX_UPLOAD_MB = config.MAX_UPLOAD_MB


# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "home_app",
    "hello_world_app",
    "timesheet_app",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "timesheet_project.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "timesheet_project.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.path.join(BASE_DIR, "data", "db.sqlite3"),
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "/static/"
# Only used by `manage.py collectstatic` (for a real deployment). During development with DEBUG
# on, runserver serves the static files straight from the apps, so nothing is collected.
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")

MEDIA_URL = "/media/"
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

# Default primary key field type
# https://docs.djangoproject.com/en/6.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


if __name__ == "__main__":
    print("Settings")
    print(f"{BASE_DIR = }")
    print(f"{DEBUG = }")
    print(f"{ALLOWED_HOSTS = }")
    print(f"{DATABASES['default']['NAME'] = }")
    print(f"{TIMESHEET_HOLIDAYS_COUNTRY = }")
    print(f"{TIMESHEET_HOLIDAYS_SUBDIVISION = }")
    print(f"{TIMESHEET_DEFAULT_DAILY_HOURS = }")
    print(f"{TIMESHEET_MAX_UPLOAD_MB = }")
    print(f"SECRET_KEY is set = {bool(SECRET_KEY)}")
