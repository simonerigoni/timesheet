import os

import pytest
from django.core.exceptions import ImproperlyConfigured

import timesheet_project.config as config
from timesheet_project.config import _env_bool, _env_list, _secret_key


def test_config_constants():
    assert config.PROJECT_NAME == "timesheet"
    assert config.ENV == os.environ.get("ENV", "local")
    assert isinstance(config.DEBUG, bool)
    assert isinstance(config.ALLOWED_HOSTS, list)


def test_env_bool_uses_default_when_unset():
    assert _env_bool("DJANGO_DEBUG", default=True, environ={}) is True
    assert _env_bool("DJANGO_DEBUG", default=False, environ={}) is False


def test_env_bool_parses_true_and_false_values():
    for raw in ("1", "true", "TRUE", "Yes", "on"):
        assert _env_bool("DJANGO_DEBUG", default=False, environ={"DJANGO_DEBUG": raw}) is True
    for raw in ("0", "false", "FALSE", "No", "off"):
        assert _env_bool("DJANGO_DEBUG", default=True, environ={"DJANGO_DEBUG": raw}) is False


def test_env_bool_rejects_invalid_value():
    with pytest.raises(ValueError, match="DJANGO_DEBUG"):
        _env_bool("DJANGO_DEBUG", default=True, environ={"DJANGO_DEBUG": "maybe"})


def test_env_list_splits_and_strips():
    assert _env_list(
        "DJANGO_ALLOWED_HOSTS",
        default=[],
        environ={"DJANGO_ALLOWED_HOSTS": "example.com, www.example.com ,"},
    ) == ["example.com", "www.example.com"]


def test_env_list_uses_default_when_unset():
    assert _env_list("DJANGO_ALLOWED_HOSTS", default=["localhost"], environ={}) == ["localhost"]


def test_env_list_blank_value_is_empty():
    assert (
        _env_list(
            "DJANGO_ALLOWED_HOSTS",
            default=["localhost"],
            environ={"DJANGO_ALLOWED_HOSTS": "  "},
        )
        == []
    )


def test_secret_key_uses_environment_value():
    assert _secret_key(environ={"DJANGO_SECRET_KEY": "prod-secret"}) == "prod-secret"


def test_secret_key_required_when_missing_or_blank():
    with pytest.raises(ImproperlyConfigured, match="DJANGO_SECRET_KEY is required"):
        _secret_key(environ={})
    with pytest.raises(ImproperlyConfigured, match="DJANGO_SECRET_KEY is required"):
        _secret_key(environ={"DJANGO_SECRET_KEY": "  "})


def _patch_config_file(monkeypatch, tmp_path):
    fake_file = tmp_path / "timesheet_project" / "config.py"
    fake_file.parent.mkdir(parents=True, exist_ok=True)
    fake_file.write_text("# placeholder")
    real_abspath = config.os.path.abspath

    def fake_abspath(path):
        if path == config.__file__ or str(path).endswith("timesheet_project/config.py"):
            return str(fake_file)
        return real_abspath(path)

    monkeypatch.setattr(config.os.path, "abspath", fake_abspath)


def test_load_local_settings_from_dotenv(tmp_path, monkeypatch):
    monkeypatch.delenv("DJANGO_ALLOWED_HOSTS", raising=False)
    (tmp_path / ".env").write_text("DJANGO_ALLOWED_HOSTS=from-file.example\n")
    _patch_config_file(monkeypatch, tmp_path)
    config._load_local_settings()
    assert config.os.getenv("DJANGO_ALLOWED_HOSTS") == "from-file.example"


def test_load_local_settings_does_not_override_existing_vars(tmp_path, monkeypatch):
    monkeypatch.setenv("DJANGO_DEBUG", "false")
    (tmp_path / ".env").write_text("DJANGO_DEBUG=true\n")
    _patch_config_file(monkeypatch, tmp_path)
    config._load_local_settings()
    assert config.os.getenv("DJANGO_DEBUG") == "false"


def test_load_local_settings_missing_file_raises(tmp_path, monkeypatch):
    _patch_config_file(monkeypatch, tmp_path)
    with pytest.raises(Exception, match=r"Error: \.env was not found in the project folder"):
        config._load_local_settings()


def test_django_env_setting_is_exposed():
    from django.conf import settings as django_settings

    expected = os.environ.get("ENV", "local")
    assert django_settings.ENV == expected
