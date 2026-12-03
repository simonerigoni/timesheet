"""The holidays country and the length of a working day come from Django settings."""

from datetime import date

import pytest
from django.test import override_settings

from timesheet_app.bulk_edit import set_hours_type
from timesheet_app.forms import WorkingDayForm
from timesheet_app.models import TimesheetDay, WorkingDay
from timesheet_app.reports import get_day_data
from timesheet_app.years import create_year

pytestmark = pytest.mark.django_db

YEAR = 2099


def _form(office_hours, **hours):
    data = {
        "date": "2099-01-05",
        "office_working_hours": office_hours,
        "extra_time_working_hours": 0,
        "vacation_hours": 0,
        "par_hours": 0,
        "cigo_hours": 0,
        "mild_illness_hours": 0,
        "sick_leave_hours": 0,
        "generic_permit_hours": 0,
        "smartworking_hours": 0,
        "reduction_working_hours": 0,
    }
    data.update(hours)
    return WorkingDayForm(data)


def test_create_year_marks_milan_and_italian_holidays_by_default():
    create_year(YEAR)
    assert TimesheetDay.objects.get(date=date(YEAR, 12, 7)).day_type == "NWD"  # Sant'Ambrogio
    assert TimesheetDay.objects.get(date=date(YEAR, 6, 2)).day_type == "NWD"  # Republic Day
    monday = TimesheetDay.objects.get(date=date(YEAR, 1, 5))
    assert monday.day_type == "WOD"
    assert WorkingDay.objects.get(date=monday.date).office_working_hours == 8


@override_settings(TIMESHEET_HOLIDAYS_COUNTRY="US", TIMESHEET_HOLIDAYS_SUBDIVISION=None)
def test_create_year_uses_the_configured_holidays_country():
    create_year(YEAR)
    # 7 Dec is a Monday in 2099: a working day in the US, a holiday in Milan.
    assert TimesheetDay.objects.get(date=date(YEAR, 12, 7)).day_type == "WOD"
    assert TimesheetDay.objects.get(date=date(YEAR, 6, 2)).day_type == "WOD"


@override_settings(TIMESHEET_DEFAULT_DAILY_HOURS=6)
def test_create_year_uses_the_configured_daily_hours():
    create_year(YEAR)
    monday = WorkingDay.objects.get(date=date(YEAR, 1, 5))
    assert monday.office_working_hours == 6
    sunday = WorkingDay.objects.get(date=date(YEAR, 1, 4))
    assert sunday.office_working_hours == 0


@override_settings(TIMESHEET_DEFAULT_DAILY_HOURS=6)
def test_workingday_form_requires_the_configured_daily_hours():
    assert _form(6).is_valid()
    form = _form(8)
    assert form.is_valid() is False
    assert "must add up to 6" in form.non_field_errors()[0]


@override_settings(TIMESHEET_DEFAULT_DAILY_HOURS=6)
def test_bulk_edit_and_report_use_the_configured_daily_hours():
    TimesheetDay.objects.create(date=date(YEAR, 1, 5), day_type="WOD")
    TimesheetDay.objects.create(date=date(YEAR, 1, 6), day_type="NWD")
    WorkingDay.objects.create(date=date(YEAR, 1, 5), office_working_hours=6)
    WorkingDay.objects.create(date=date(YEAR, 1, 6), office_working_hours=0)
    set_hours_type(date(YEAR, 1, 5), date(YEAR, 1, 6), "vacation_hours")
    working = WorkingDay.objects.get(date=date(YEAR, 1, 5))
    rest = WorkingDay.objects.get(date=date(YEAR, 1, 6))
    assert (working.vacation_hours, working.office_working_hours) == (6, 0)
    assert rest.get_sum_hours() == 0
    assert get_day_data([YEAR]) == {
        "Working Day": (1, 6),
        "Non Working Day": (1, 6),
        "Total": (2, 12),
    }
