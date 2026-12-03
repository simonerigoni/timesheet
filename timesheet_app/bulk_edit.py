"""Massive edit: change the day type, or the kind of hours, of every day in a date range."""

from datetime import date

from django.conf import settings

from .models import TimesheetDay, WorkingDay

# Choice shown in the massive edit form -> TimesheetDay.day_type
DAY_TYPES = {"Working Day": "WOD", "Non Working Day": "NWD"}

# Choice shown in the massive edit form -> the WorkingDay field that gets all the 8 hours
HOURS_FIELDS = {
    "Working Hours": "office_working_hours",
    "Vacation Hours": "vacation_hours",
    "PAR Hours": "par_hours",
    "CIGO Hours": "cigo_hours",
    "Mild Illness Hours": "mild_illness_hours",
    "Sick Leave Hours": "sick_leave_hours",
    "Generic Permit Hours": "generic_permit_hours",
    "Smartworking Hours": "smartworking_hours",
    "Reduction of Working Hours": "reduction_working_hours",
}


def set_day_type(start: date, end: date, day_type: str) -> None:
    """Give every day from start to end (included) the day type, and reset its hours to match.

    A day that has no working day row is left alone.
    """
    working_days = {
        working_day.date: working_day
        for working_day in WorkingDay.objects.filter(date__range=[start, end])
    }
    for timesheet_day in TimesheetDay.objects.filter(date__range=[start, end]):
        working_day = working_days.get(timesheet_day.date)
        if working_day is None:
            continue
        timesheet_day.day_type = day_type
        working_day.reset_for_day_type(day_type)
        timesheet_day.save()
        working_day.save()


def set_hours_type(start: date, end: date, hours_field: str) -> None:
    """Put a full day of hours of every working day from start to end (included) in one kind.

    Non working days are left alone.
    """
    working_dates = set(
        TimesheetDay.objects.filter(date__range=[start, end], day_type="WOD").values_list(
            "date", flat=True
        )
    )
    for working_day in WorkingDay.objects.filter(date__range=[start, end]):
        if working_day.date not in working_dates:
            continue
        working_day.set_zero_hours()
        setattr(working_day, hours_field, settings.TIMESHEET_DEFAULT_DAILY_HOURS)
        working_day.save()
