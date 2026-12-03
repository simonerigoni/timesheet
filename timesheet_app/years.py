"""Create and delete the calendar rows of a whole year: days, working days and paychecks."""

import calendar
import datetime

import holidays
from django.db import transaction

from .models import Paycheck, TimesheetDay, WorkingDay

# Day of the month on which the paycheck of each month is created.
PAYCHECK_DAY = 27


def _days_of_year(year: int) -> list[datetime.date]:
    first_day = datetime.date(year, 1, 1)
    days_in_year = 366 if calendar.isleap(year) else 365
    return [first_day + datetime.timedelta(days=number) for number in range(days_in_year)]


def _holidays_of(year: int) -> set[datetime.date]:
    """Italian public holidays, plus Sant'Ambrogio (patron of Milan)."""
    holiday_dates = set(holidays.Italy(years=year))
    holiday_dates.add(datetime.date(year, 12, 7))
    return holiday_dates


@transaction.atomic
def create_year(year: int) -> None:
    """Add every day of the year and one empty paycheck per month.

    Weekends and holidays are non working days with no hours, all the other days are working days
    with 8 office hours.
    """
    holiday_dates = _holidays_of(year)
    timesheet_days = []
    working_days = []
    for day in _days_of_year(year):
        is_working = day.weekday() < 5 and day not in holiday_dates  # Monday is 0, Saturday is 5
        timesheet_days.append(TimesheetDay(date=day, day_type="WOD" if is_working else "NWD"))
        working_days.append(WorkingDay(date=day, office_working_hours=8 if is_working else 0))
    TimesheetDay.objects.bulk_create(timesheet_days)
    WorkingDay.objects.bulk_create(working_days)
    Paycheck.objects.bulk_create(
        Paycheck(date=datetime.date(year, month, PAYCHECK_DAY)) for month in range(1, 13)
    )


@transaction.atomic
def delete_year(year: int) -> None:
    """Remove every day and paycheck of the year."""
    TimesheetDay.objects.filter(date__year=year).delete()
    WorkingDay.objects.filter(date__year=year).delete()
    Paycheck.objects.filter(date__year=year).delete()
