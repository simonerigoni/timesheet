# Config
#
# python -m timesheet_project.config

import os
from collections.abc import Mapping

from django.core.exceptions import ImproperlyConfigured

PROJECT_NAME = "timesheet"

_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}


def _load_local_settings():
    """
    Load the local settings
    """
    from dotenv import load_dotenv

    current_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(current_dir, "../.env")

    if os.path.isfile(env_path):
        # Use the resolved path so this works regardless of cwd.
        # override=False: process environment wins over .env.
        load_dotenv(env_path, override=False)
    else:
        raise Exception("Error: .env was not found in the project folder")


def _environ(environ: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if environ is None else environ


def _env_bool(name: str, default: bool, environ: Mapping[str, str] | None = None) -> bool:
    """Parse a boolean environment variable."""
    raw = _environ(environ).get(name)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    raise ValueError(
        f"Invalid boolean for {name}: {raw!r}. Use true/false, 1/0, yes/no, or on/off."
    )


def _env_list(name: str, default: list[str], environ: Mapping[str, str] | None = None) -> list[str]:
    """Parse a comma-separated environment variable into a list of items."""
    raw = _environ(environ).get(name)
    if raw is None:
        return list(default)
    return [item for item in (part.strip() for part in raw.split(",")) if item]


def _secret_key(environ: Mapping[str, str] | None = None) -> str:
    """Return DJANGO_SECRET_KEY, or raise if it is missing or blank."""
    raw = _environ(environ).get("DJANGO_SECRET_KEY")
    if raw is not None and raw.strip():
        return raw
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is required")


def _env_int(
    name: str,
    default: int,
    environ: Mapping[str, str] | None = None,
    *,
    minimum: int,
    maximum: int | None = None,
) -> int:
    """Parse an integer environment variable and check it is in range."""
    raw = _environ(environ).get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ImproperlyConfigured(f"{name} must be an integer") from None
    if value < minimum or (maximum is not None and value > maximum):
        if maximum is None:
            raise ImproperlyConfigured(f"{name} must be >= {minimum}")
        raise ImproperlyConfigured(f"{name} must be >= {minimum} and <= {maximum}")
    return value


def _default_daily_hours(environ: Mapping[str, str] | None = None) -> int:
    """Hours in a working day. Defaults to 8. Must be between 1 and 24."""
    return _env_int("TIMESHEET_DEFAULT_DAILY_HOURS", 8, environ, minimum=1, maximum=24)


def _max_upload_mb(environ: Mapping[str, str] | None = None) -> int:
    """Maximum size of a payslip upload, in megabytes. Defaults to 5."""
    return _env_int("TIMESHEET_MAX_UPLOAD_MB", 5, environ, minimum=1)


def _annual_leave_days(environ: Mapping[str, str] | None = None) -> int:
    """Yearly vacation allowance in days (ferie). Defaults to 26."""
    return _env_int("TIMESHEET_ANNUAL_LEAVE_DAYS", 26, environ, minimum=0)


def _holidays_place(environ: Mapping[str, str] | None = None) -> tuple[str, str | None]:
    """Country and optional subdivision used for public holidays.

    Defaults to Italy and Milan (MI), which is what the application used to hard-code
    (national Italian holidays plus Sant'Ambrogio). A blank subdivision means national
    holidays only. If the subdivision is unset, Milan is used only when the country is IT.
    """
    import holidays

    raw_country = _environ(environ).get("TIMESHEET_HOLIDAYS_COUNTRY")
    country = (raw_country or "IT").strip() or "IT"
    raw_subdiv = _environ(environ).get("TIMESHEET_HOLIDAYS_SUBDIVISION")
    if raw_subdiv is None:
        subdiv: str | None = "MI" if country == "IT" else None
    else:
        subdiv = raw_subdiv.strip() or None
    try:
        holidays.country_holidays(country, subdiv=subdiv, years=2000)
    except NotImplementedError as exc:
        setting = (
            "TIMESHEET_HOLIDAYS_SUBDIVISION"
            if subdiv is not None and "subdivision" in str(exc).lower()
            else "TIMESHEET_HOLIDAYS_COUNTRY"
        )
        raise ImproperlyConfigured(f"{setting} is not valid: {exc}") from exc
    return country, subdiv


if not os.getenv("ENV"):
    _load_local_settings()

ENV = os.getenv("ENV", "local")
DEBUG = _env_bool("DJANGO_DEBUG", default=True)
SECRET_KEY = _secret_key()
ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", default=[])
HOLIDAYS_COUNTRY, HOLIDAYS_SUBDIVISION = _holidays_place()
DEFAULT_DAILY_HOURS = _default_daily_hours()
ANNUAL_LEAVE_DAYS = _annual_leave_days()
MAX_UPLOAD_MB = _max_upload_mb()

if __name__ == "__main__":
    print("Config")
    print(f"{PROJECT_NAME = }")
    print(f"{ENV = }")
    print(f"{DEBUG = }")
    print(f"{ALLOWED_HOSTS = }")
    print(f"{HOLIDAYS_COUNTRY = }")
    print(f"{HOLIDAYS_SUBDIVISION = }")
    print(f"{DEFAULT_DAILY_HOURS = }")
    print(f"{ANNUAL_LEAVE_DAYS = }")
    print(f"{MAX_UPLOAD_MB = }")
    print(f"SECRET_KEY is set = {bool(SECRET_KEY)}")
