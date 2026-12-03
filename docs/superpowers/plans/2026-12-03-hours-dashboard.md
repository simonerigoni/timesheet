# Hours Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `/dashboard/` page that shows hours worked versus target, overtime and leave left for a selected year, with a Chart.js monthly bar chart.

**Architecture:** Computation lives in a small `timesheet_app/dashboard.py` module. The view stays thin: parse `?year=`, call the module, render the template. Chart data is passed with the `json_script` template tag. Chart.js stays included only in `home_app/templates/home/home.html`, so the later CDN branch changes one line.

**Tech Stack:** Python 3.15, Django 6.1, pytest-django, existing vendored Chart.js, python-dotenv (already a dependency). No new packages.

## Global Constraints

- Work only on the box in `/workspace/repo-fixes/timesheet-dashboard`, branch `feat/hours-dashboard` from `origin/master` (`7fa9062`). Never push. Never touch `/workspace/repo-fixes/timesheet` or Simone's machines.
- Simplicity first: clear names, small functions, no new dependencies, comments explain why.
- TDD: failing test first, watch it fail, then minimal code.
- Small commits. Never print secrets.
- Default daily hours stay hard-coded as one named constant (`DEFAULT_DAILY_HOURS = 8`) so the other branch can replace it with a setting later. Keep it aligned with `reports.HOURS_PER_DAY`.
- Leave is hours-based in the models (there is no leave day type; day types are only WOD and NWD). Annual leave counts only `vacation_hours` (Italian ferie). PAR, sick leave, CIGO, mild illness and generic permits are separate entitlements and are not subtracted from `TIMESHEET_ANNUAL_LEAVE_DAYS`. Days taken = vacation hours / `DEFAULT_DAILY_HOURS`.
- Hours worked = office + extra + smartworking hours. Vacation and other absence hours do not count as worked.
- Target for a period = number of `TimesheetDay` rows with `day_type="WOD"` in that period × `DEFAULT_DAILY_HOURS`.
- Overtime = hours worked − target, and may be negative (a deficit).
- A year with no data renders zeros and must not 500.

## File structure

| Path | Responsibility |
|---|---|
| `timesheet_project/config.py` | Add `TIMESHEET_ANNUAL_LEAVE_DAYS` (default 26, non-negative int) |
| `.env.example` | Document the new setting in the same comment style |
| `tests/test_config.py` | Parser and default tests for the new setting |
| `timesheet_app/dashboard.py` | Pure-ish year summary: target, worked, overtime, leave, per-month series |
| `timesheet_app/test_dashboard.py` | Unit tests for the dashboard numbers and year default |
| `timesheet_app/views.py` | Thin `dashboard` view |
| `timesheet_project/urls.py` | `path("dashboard/", ..., name="dashboard")` |
| `timesheet_app/templates/timesheet/dashboard.html` | Summary numbers, bar chart, optional leave doughnut |
| `home_app/templates/home/home.html` | Navbar link; Chart.js include stays here only |
| `timesheet_app/templates/timesheet/timesheet.html` | Home-page link next to Massive edit |
| `README.md` | Local configuration + Results screenshot |
| `images/dashboard.png` | Screenshot if a headless capture is practical |

## How the numbers are computed

- **Hours worked:** sum of `office_working_hours + extra_time_working_hours + smartworking_hours` in the year (or month).
- **Target:** count of working days (`TimesheetDay.day_type == "WOD"`) × `DEFAULT_DAILY_HOURS` (8).
- **Overtime:** hours worked − target (negative means a deficit).
- **Leave taken:** `vacation_hours / DEFAULT_DAILY_HOURS` days.
- **Leave left:** `TIMESHEET_ANNUAL_LEAVE_DAYS` (default 26) − leave taken. May be negative if more vacation was taken than the allowance.
- **Default year:** `?year=` when it is a valid year; otherwise the current calendar year if it has data; otherwise the latest year with data; otherwise the current calendar year (shown as zeros).

---

### Task 1: Annual leave setting

**Files:**
- Modify: `timesheet_project/config.py`, `.env.example`, `tests/test_config.py`, `README.md` (Local configuration list only)

**Interfaces:**
- Produces: `_env_non_negative_int(name, default, environ=None) -> int`, module-level `ANNUAL_LEAVE_DAYS: int`

- [ ] **Step 1: Write the failing tests** in `tests/test_config.py`:

```python
from timesheet_project.config import _env_non_negative_int


def test_env_non_negative_int_uses_default_when_unset_or_blank():
    assert _env_non_negative_int("TIMESHEET_ANNUAL_LEAVE_DAYS", default=26, environ={}) == 26
    assert (
        _env_non_negative_int(
            "TIMESHEET_ANNUAL_LEAVE_DAYS",
            default=26,
            environ={"TIMESHEET_ANNUAL_LEAVE_DAYS": "  "},
        )
        == 26
    )


def test_env_non_negative_int_parses_zero_and_positive():
    assert (
        _env_non_negative_int(
            "TIMESHEET_ANNUAL_LEAVE_DAYS", default=26, environ={"TIMESHEET_ANNUAL_LEAVE_DAYS": "0"}
        )
        == 0
    )
    assert (
        _env_non_negative_int(
            "TIMESHEET_ANNUAL_LEAVE_DAYS",
            default=26,
            environ={"TIMESHEET_ANNUAL_LEAVE_DAYS": " 30 "},
        )
        == 30
    )


def test_env_non_negative_int_rejects_invalid_and_negative():
    with pytest.raises(ValueError, match="TIMESHEET_ANNUAL_LEAVE_DAYS"):
        _env_non_negative_int(
            "TIMESHEET_ANNUAL_LEAVE_DAYS",
            default=26,
            environ={"TIMESHEET_ANNUAL_LEAVE_DAYS": "many"},
        )
    with pytest.raises(ValueError, match="TIMESHEET_ANNUAL_LEAVE_DAYS"):
        _env_non_negative_int(
            "TIMESHEET_ANNUAL_LEAVE_DAYS", default=26, environ={"TIMESHEET_ANNUAL_LEAVE_DAYS": "-1"}
        )


def test_annual_leave_days_is_a_non_negative_int():
    assert isinstance(config.ANNUAL_LEAVE_DAYS, int)
    assert config.ANNUAL_LEAVE_DAYS >= 0
```

- [ ] **Step 2: Run tests, expect ImportError / AttributeError**

Run: `uv run pytest tests/test_config.py -v`

- [ ] **Step 3: Implement the helper and setting**

Add to `config.py`, same style as `_env_bool`:

```python
def _env_non_negative_int(name: str, default: int, environ: Mapping[str, str] | None = None) -> int:
    """Parse a non-negative integer environment variable."""
    raw = _environ(environ).get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        value = -1
    if value < 0:
        raise ValueError(f"Invalid non-negative integer for {name}: {raw!r}.")
    return value


ANNUAL_LEAVE_DAYS = _env_non_negative_int("TIMESHEET_ANNUAL_LEAVE_DAYS", default=26)
```

In `__main__`, print `print(f"{ANNUAL_LEAVE_DAYS = }")` (the value is not a secret).

Add to `.env.example`, aligned comment style:

```
# Yearly vacation allowance in days (ferie). Defaults to 26 if unset.
TIMESHEET_ANNUAL_LEAVE_DAYS=26
```

Document it in the README "Local configuration" list.

- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** `feat: add TIMESHEET_ANNUAL_LEAVE_DAYS setting`

---

### Task 2: Dashboard computation module (TDD)

**Files:**
- Create: `timesheet_app/dashboard.py`, `timesheet_app/test_dashboard.py`

**Interfaces:**
- Consumes: `TimesheetDay`, `WorkingDay`, `config.ANNUAL_LEAVE_DAYS`
- Produces:

```python
DEFAULT_DAILY_HOURS = 8  # same value as reports.HOURS_PER_DAY


@dataclass(frozen=True)
class MonthHours:
    month: int  # 1..12
    hours_worked: int
    target: int
    overtime: int


@dataclass(frozen=True)
class YearDashboard:
    year: int
    hours_worked: int
    target: int
    overtime: int
    leave_taken: float  # days
    leave_left: float  # days
    annual_leave_days: int
    months: tuple[MonthHours, ...]  # always 12 entries, January first


def default_dashboard_year(years: list[int], today: date | None = None) -> int: ...
def parse_dashboard_year(raw: str | None, years: list[int], today: date | None = None) -> int: ...
def year_dashboard(year: int, annual_leave_days: int | None = None) -> YearDashboard: ...
```

- [ ] **Step 1: Write failing tests** in `timesheet_app/test_dashboard.py` (pytest-django). Cover:
  - Empty year: all zeros, 12 month rows, leave left equals the allowance.
  - One working day with 8 office hours: worked 8, target 8, overtime 0.
  - One working day with 8 office + 2 extra: worked 10, target 8, overtime 2.
  - One working day with 8 vacation hours (0 office): worked 0, target 8, overtime -8, leave taken 1, leave left allowance − 1.
  - Smartworking counts as worked; PAR / sick leave / generic permit / CIGO / RWH do not count as worked and do not reduce annual leave.
  - Non-working day does not add to the target, even if it has hours recorded.
  - Hours in January and February are split into the right month rows; yearly totals add them up.
  - `default_dashboard_year`: current year if present, else the latest year, else current calendar year.
  - `parse_dashboard_year`: valid `?year=` wins; invalid or empty falls back to the default; years such as `0` or `10000` are invalid.

- [ ] **Step 2: Run tests, expect FAIL** (module missing)
- [ ] **Step 3: Implement `dashboard.py`**
- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** `feat: compute hours, target, overtime and leave left`

---

### Task 3: Dashboard page

**Files:**
- Create: `timesheet_app/templates/timesheet/dashboard.html`
- Modify: `timesheet_app/views.py`, `timesheet_project/urls.py`, `home_app/templates/home/home.html`, `timesheet_app/templates/timesheet/timesheet.html`
- Test: add view tests to `timesheet_app/test_dashboard.py`

**Interfaces:**
- Consumes: `year_dashboard`, `parse_dashboard_year`, `get_years`
- Produces: `dashboard` view at `/dashboard/`, url name `dashboard`

- [ ] **Step 1: Write failing view tests**
  - `GET /dashboard/` with no data: 200, current year, zeros in the page.
  - `GET /dashboard/?year=1990` with no 1990 data: 200, zeros, no 500.
  - `GET /dashboard/?year=2099` after creating a known day: summary numbers appear in the HTML.
  - Page contains `json_script` ids for the monthly (and leave) chart data, and canvas elements.
  - Navbar on the home page links to `/dashboard/`.
  - Invalid `?year=abc` still returns 200.

- [ ] **Step 2: Run tests, expect FAIL** (404)
- [ ] **Step 3: Implement the thin view, url, template and links**

View sketch:

```python
def dashboard(request):
    years = get_years()
    year = parse_dashboard_year(request.GET.get("year"), years)
    summary = year_dashboard(year)
    return render(
        request,
        "timesheet/dashboard.html",
        {
            "year": year,
            "years": years,
            "prev_year": urlencode({"year": year - 1}),
            "next_year": urlencode({"year": year + 1}),
            "summary": summary,
            "monthly_chart": {
                "labels": [calendar.month_abbr[m.month] for m in summary.months],
                "hours_worked": [m.hours_worked for m in summary.months],
                "targets": [m.target for m in summary.months],
            },
            "leave_chart": {
                "taken": summary.leave_taken,
                "left": max(summary.leave_left, 0),
            },
        },
    )
```

Template: extend `home/home.html` (Chart.js is already loaded there; do not add a second `<script src>` for it). Use `{% load static %}` only if needed. Pass charts with:

```html
{{ monthly_chart|json_script:"monthly-chart-data" }}
{{ leave_chart|json_script:"leave-chart-data" }}
```

and read them with `JSON.parse(document.getElementById(...).textContent)`. Prev/next year buttons like `year.html`. A short list of years that have data. Summary cards/numbers for hours worked, target, overtime and leave left.

Navbar: add a Dashboard link next to Home. Home body: add a Dashboard link next to Massive edit.

- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** `feat: add /dashboard/ hours page`

---

### Task 4: README, screenshot, verification

**Files:** `README.md`, `images/dashboard.png` (if practical), `COVERAGE.md`

- [ ] Add a short Results paragraph and screenshot for the dashboard. Document the number definitions (worked / target / overtime / leave) in the README.
- [ ] If playwright can capture a page headlessly after `migrate` + `seed_demo_data` + `runserver`, save `images/dashboard.png`. Skip if impractical (for example no browser, flaky capture).
- [ ] Run the full verification: pytest with coverage (regenerate `COVERAGE.md`), `uv run pre-commit run --all-files`, `manage.py check`, `makemigrations --check`, fresh `migrate` + `seed_demo_data`, runserver smoke of `/dashboard/` with data and with an empty year, gitleaks on the range.
- [ ] Self review (requesting-code-review).
- [ ] Commit docs and coverage: `docs: document the hours dashboard`

