# CDN, payslip limits and configurable holidays Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Load front-end libraries from a pinned CDN, reject non-PDF or oversized payslips, and make the holidays country and the length of a working day configurable from the environment.

**Architecture:** New settings live in `timesheet_project/config.py` and are exposed on Django settings, like the existing secret-key pattern. Payslip rules are Django validators on `Paycheck.payslip`. The calendar uses `holidays.country_holidays` with those settings. Templates in `home/home.html` point at jsDelivr; the project's `styles.css` stays local.

**Tech Stack:** Python 3.15, Django 6.1, holidays, pytest-django, jsDelivr with Subresource Integrity.

## Global Constraints

- Work only on the box in `/workspace/repo-fixes/timesheet`, branch `feat/cdn-uploads-config` from `origin/master` (`7fa9062`). Never push.
- Simplicity and readability first. TDD: failing tests before production code.
- Defaults must keep current behaviour: country `IT`, Milan (`MI`, which includes Sant'Ambrogio), 8-hour days, seed_demo_data stays deterministic.
- `TIMESHEET_DEFAULT_DAILY_HOURS` must be > 0 and <= 24. An unknown holidays country (or an invalid subdivision) raises `ImproperlyConfigured`.
- `TIMESHEET_MAX_UPLOAD_MB` defaults to 5. Payslips: `.pdf` extension, size limit, content starts with `%PDF-`.
- CDN libraries stay on the same major (and current exact) versions, with `integrity` (sha384, computed from the real files) and `crossorigin="anonymous"`.
- `.env.example` and the README "Local configuration" section follow the existing comment style. Config `__main__` prints the new values (they are not secrets).
- `COVERAGE.md` stays tracked and is regenerated.

## CDN pins (computed 2026-12-03 from the jsDelivr files)

| Library | Version | URL |
|---|---|---|
| Bootstrap CSS | 4.5.0 | `https://cdn.jsdelivr.net/npm/bootstrap@4.5.0/dist/css/bootstrap.min.css` sha384-9aIt2nRpC12Uk9gS9baDl411NQApFmC26EwAOH8WgZl5MYYxFfc+NcPb1dKGj7Sk |
| jQuery slim | 3.5.1 | `https://cdn.jsdelivr.net/npm/jquery@3.5.1/dist/jquery.slim.min.js` sha384-DfXdz2htPH0lsSSs5nCTpuj/zy4C+OGpamoFVy38MVBnE+IbbVYUew+OrCXaRkfj |
| Bootstrap JS bundle | 4.5.0 | `https://cdn.jsdelivr.net/npm/bootstrap@4.5.0/dist/js/bootstrap.bundle.min.js` sha384-1CmrxMRARb6aLqgBO7yyAxTOQE2AKb9GfXnEo760AUcUmFx3ibVJJAzGytlQcNXd |
| Chart.js | 2.9.3 | `https://cdn.jsdelivr.net/npm/chart.js@2.9.3/dist/Chart.min.js` sha384-i+dHPTzZw7YVZOx9lbH5l6lP74sLRtMtwN2XjVqjf3uAGAREAF4LMIUDTWEVs4LI |
| bootstrap-select CSS | 1.13.14 | `https://cdn.jsdelivr.net/npm/bootstrap-select@1.13.14/dist/css/bootstrap-select.min.css` sha384-2SvkxRa9G/GlZMyFexHk+WN9p0n2T+r38dvBmw5l2/J3gjUcxs9R1GwKs0seeSh3 |
| bootstrap-select JS | 1.13.14 | `https://cdn.jsdelivr.net/npm/bootstrap-select@1.13.14/dist/js/bootstrap-select.min.js` sha384-SfMwgGnc3UiUUZF50PsPetXLqH2HSl/FmkMW/Ja3N2WaJ/fHLbCHPUsXzzrM6aet |

The template currently also loads a standalone `@popperjs/core` 2.4.2. Bootstrap 4.5's `bootstrap.bundle.min.js` already includes Popper 1.x, which is what Bootstrap 4 uses, so the extra file is dropped.

## File structure

| Path | Responsibility |
|---|---|
| `timesheet_project/config.py` | Parse and validate the new env vars |
| `timesheet_project/settings.py` | Expose them as `TIMESHEET_*` settings |
| `timesheet_app/years.py` | Holidays and default office hours from settings |
| `timesheet_app/forms.py`, `bulk_edit.py`, `reports.py`, `models.py` | Daily hours from settings |
| `timesheet_app/validators.py` | PDF content and upload size |
| `home_app/templates/home/home.html` | CDN tags; local `styles.css` only |
| `.env.example`, `README.md` | Document the new settings |

## Tasks

### Task 1: Configurable holidays and daily hours (TDD)

- [ ] Extend `tests/test_config.py` for country, subdivision and daily hours (defaults, validation). Fail because the helpers do not exist.
- [ ] Add `_env_int`, `_holidays_place`, `HOLIDAYS_COUNTRY`, `HOLIDAYS_SUBDIVISION`, `DEFAULT_DAILY_HOURS` in config; expose them on settings; print them in `__main__`.
- [ ] Default country `IT`. If the subdivision is unset, use `MI` when the country is `IT` (keeps Sant'Ambrogio) and none otherwise. A blank subdivision means national holidays only.
- [ ] Point `years._holidays_of`, `create_year`, `WorkingDay.reset_for_day_type`, `WorkingDayForm.clean`, `bulk_edit.set_hours_type` and `reports.get_day_data` at `settings.TIMESHEET_DEFAULT_DAILY_HOURS`. Field `MaxValueValidator` becomes 24 (a day cannot have more hours than that); the form still requires the non-extra hours to add up to the configured daily hours.
- [ ] Tests: Italian default still marks 7 Dec as non-working; a different country does not; `override_settings` changes the office hours of a new year and the form sum. `seed_demo_data` still produces 731 days with the defaults.
- [ ] Update `.env.example` and the README. Commit.

### Task 2: Payslip PDF and size limit (TDD)

- [ ] Tests for a valid PDF, a `.txt` (or other) extension, a `.pdf` whose content does not start with `%PDF-`, and a file over the size limit (override the limit so the test file can stay small). The form shows a clear error. Empty payslip stays allowed.
- [ ] `FileExtensionValidator(["pdf"])`, a size validator that reads `TIMESHEET_MAX_UPLOAD_MB` at validation time, and a content validator. Default 5 MB, must be >= 1.
- [ ] `makemigrations` and commit the migration.

### Task 3: Load libraries from jsDelivr

- [ ] Page test: home HTML contains the pinned CDN URLs, `integrity` and `crossorigin`, and still references local `styles.css`; it no longer references the vendored static paths.
- [ ] Update `home/home.html`, delete the vendored files, keep `timesheet_app/static/timesheet/css/styles.css`.
- [ ] Smoke: runserver pages 200 and contain the CDN URLs; `collectstatic` only has `styles.css` from the project (plus Django admin). Commit.

### Task 4: Verify and review

- [ ] pytest + coverage, regenerate `COVERAGE.md`, pre-commit, `manage.py check`, `makemigrations --check`, fresh migrate + seed, runserver, gitleaks on the range, self-review.
