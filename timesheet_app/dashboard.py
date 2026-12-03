"""Hours versus target, overtime and leave left for a year.

The default daily hours are hard-coded here so the later configurable-hours branch
can replace DEFAULT_DAILY_HOURS in one place. Keep the value equal to reports.HOURS_PER_DAY.
"""

from dataclasses import dataclass
from datetime import date

from timesheet_project import config

from .models import TimesheetDay, WorkingDay

# Same 8-hour day the report uses (reports.HOURS_PER_DAY).
DEFAULT_DAILY_HOURS = 8

# Hours that count as time actually worked. Vacation and other absence types do not.
WORKED_HOUR_FIELDS = (
    "office_working_hours",
    "extra_time_working_hours",
    "smartworking_hours",
)

# Annual leave is vacation (ferie) only. PAR, sick leave, CIGO, mild illness and
# generic permits are separate entitlements and are not subtracted from the allowance.
LEAVE_HOUR_FIELD = "vacation_hours"


@dataclass(frozen=True)
class MonthHours:
    month: int
    hours_worked: int
    target: int
    overtime: int


@dataclass(frozen=True)
class YearDashboard:
    year: int
    hours_worked: int
    target: int
    overtime: int
    leave_taken: float
    leave_left: float
    annual_leave_days: int
    months: tuple[MonthHours, ...]


def default_dashboard_year(years: list[int], today: date | None = None) -> int:
    """Current year when it has data, otherwise the latest year, otherwise the calendar year."""
    today = today or date.today()
    if today.year in years:
        return today.year
    if years:
        return max(years)
    return today.year


def parse_dashboard_year(raw: str | None, years: list[int], today: date | None = None) -> int:
    """The year from ?year=, or the default when it is missing or not a valid year."""
    if raw and raw.isdecimal():
        year = int(raw)
        if 1 <= year <= date.max.year:
            return year
    return default_dashboard_year(years, today)


def _worked_hours(day: WorkingDay) -> int:
    return sum(getattr(day, field) for field in WORKED_HOUR_FIELDS)


def year_dashboard(year: int, annual_leave_days: int | None = None) -> YearDashboard:
    """Summary numbers and per-month series for one year. A year with no data is all zeros."""
    if annual_leave_days is None:
        annual_leave_days = config.ANNUAL_LEAVE_DAYS

    target_by_month = [0] * 12
    worked_by_month = [0] * 12
    vacation_hours = 0

    for day in TimesheetDay.objects.filter(date__year=year):
        if day.day_type == "WOD":
            target_by_month[day.date.month - 1] += DEFAULT_DAILY_HOURS

    for day in WorkingDay.objects.filter(date__year=year):
        worked_by_month[day.date.month - 1] += _worked_hours(day)
        vacation_hours += getattr(day, LEAVE_HOUR_FIELD)

    months = tuple(
        MonthHours(
            month=index + 1,
            hours_worked=worked_by_month[index],
            target=target_by_month[index],
            overtime=worked_by_month[index] - target_by_month[index],
        )
        for index in range(12)
    )
    hours_worked = sum(worked_by_month)
    target = sum(target_by_month)
    leave_taken = vacation_hours / DEFAULT_DAILY_HOURS
    return YearDashboard(
        year=year,
        hours_worked=hours_worked,
        target=target,
        overtime=hours_worked - target,
        leave_taken=leave_taken,
        leave_left=annual_leave_days - leave_taken,
        annual_leave_days=annual_leave_days,
        months=months,
    )
