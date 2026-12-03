"""Unit tests for the hours dashboard numbers and year selection."""

from datetime import date

import pytest
from django.test import override_settings

from timesheet_app.models import TimesheetDay, WorkingDay

pytestmark = pytest.mark.django_db

YEAR = 2099


def _add_day(day, day_type="WOD", **hours):
    """Create a TimesheetDay and its WorkingDay (office hours follow the day type by default)."""
    TimesheetDay.objects.create(date=day, day_type=day_type)
    hours.setdefault("office_working_hours", 8 if day_type == "WOD" else 0)
    return WorkingDay.objects.create(date=day, **hours)


def test_empty_year_is_all_zeros():
    from timesheet_app.dashboard import year_dashboard

    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.year == YEAR
    assert summary.hours_worked == 0
    assert summary.target == 0
    assert summary.overtime == 0
    assert summary.leave_taken == 0
    assert summary.leave_left == 26
    assert summary.annual_leave_days == 26
    assert len(summary.months) == 12
    assert [month.month for month in summary.months] == list(range(1, 13))
    assert all(
        month.hours_worked == 0 and month.target == 0 and month.overtime == 0
        for month in summary.months
    )


def test_full_office_day_meets_the_target():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=8)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 8
    assert summary.target == 8
    assert summary.overtime == 0
    assert summary.months[0].hours_worked == 8
    assert summary.months[0].target == 8
    assert summary.months[0].overtime == 0


def test_extra_hours_count_as_overtime():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=8, extra_time_working_hours=2)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 10
    assert summary.target == 8
    assert summary.overtime == 2


def test_vacation_day_is_a_deficit_and_uses_leave():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=0, vacation_hours=8)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 0
    assert summary.target == 8
    assert summary.overtime == -8
    assert summary.leave_taken == 1
    assert summary.leave_left == 25


def test_half_day_of_vacation_is_half_a_leave_day():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=4, vacation_hours=4)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 4
    assert summary.target == 8
    assert summary.overtime == -4
    assert summary.leave_taken == 0.5
    assert summary.leave_left == 25.5


@override_settings(TIMESHEET_DEFAULT_DAILY_HOURS=6)
def test_target_and_leave_use_the_configured_daily_hours():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=0, vacation_hours=6)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.target == 6
    assert summary.hours_worked == 0
    assert summary.overtime == -6
    assert summary.leave_taken == 1
    assert summary.leave_left == 25


def test_smartworking_counts_as_worked_hours():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=0, smartworking_hours=8)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 8
    assert summary.target == 8
    assert summary.overtime == 0
    assert summary.leave_taken == 0


def test_other_absence_hours_are_not_worked_and_are_not_annual_leave():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=0, par_hours=8)
    _add_day(date(YEAR, 1, 6), office_working_hours=0, sick_leave_hours=8)
    _add_day(date(YEAR, 1, 7), office_working_hours=0, generic_permit_hours=8)
    _add_day(date(YEAR, 1, 8), office_working_hours=0, cigo_hours=8)
    _add_day(date(YEAR, 1, 9), office_working_hours=0, reduction_working_hours=8)
    _add_day(date(YEAR, 1, 12), office_working_hours=0, mild_illness_hours=8)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.hours_worked == 0
    assert summary.target == 48
    assert summary.overtime == -48
    assert summary.leave_taken == 0
    assert summary.leave_left == 26


def test_non_working_day_does_not_add_to_the_target():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 3), day_type="NWD")
    summary = year_dashboard(YEAR, annual_leave_days=26)
    assert summary.target == 0
    assert summary.hours_worked == 0
    assert summary.overtime == 0


def test_hours_are_split_by_month():
    from timesheet_app.dashboard import year_dashboard

    _add_day(date(YEAR, 1, 5), office_working_hours=8, extra_time_working_hours=1)
    _add_day(date(YEAR, 2, 3), office_working_hours=8)
    _add_day(date(YEAR, 2, 4), office_working_hours=0, vacation_hours=8)
    summary = year_dashboard(YEAR, annual_leave_days=26)
    january, february = summary.months[0], summary.months[1]
    assert january.hours_worked == 9
    assert january.target == 8
    assert january.overtime == 1
    assert february.hours_worked == 8
    assert february.target == 16
    assert february.overtime == -8
    assert summary.hours_worked == 17
    assert summary.target == 24
    assert summary.overtime == -7
    assert summary.leave_taken == 1
    assert all(month.hours_worked == 0 and month.target == 0 for month in summary.months[2:])


def test_default_dashboard_year_prefers_the_current_year():
    from timesheet_app.dashboard import default_dashboard_year

    today = date(2026, 12, 3)
    assert default_dashboard_year([2019, 2020, 2026], today=today) == 2026


def test_default_dashboard_year_falls_back_to_the_latest_year():
    from timesheet_app.dashboard import default_dashboard_year

    today = date(2026, 12, 3)
    assert default_dashboard_year([2019, 2020], today=today) == 2020


def test_default_dashboard_year_uses_the_calendar_year_when_empty():
    from timesheet_app.dashboard import default_dashboard_year

    today = date(2026, 12, 3)
    assert default_dashboard_year([], today=today) == 2026


def test_parse_dashboard_year_uses_a_valid_query_value():
    from timesheet_app.dashboard import parse_dashboard_year

    today = date(2026, 12, 3)
    assert parse_dashboard_year("2019", [2019, 2020], today=today) == 2019
    # A year with no data is still accepted, so the empty-year page can render zeros.
    assert parse_dashboard_year("1990", [2019, 2020], today=today) == 1990


@pytest.mark.parametrize("raw", [None, "", "abc", "0", "10000", "-1", "2019.5"])
def test_parse_dashboard_year_falls_back_when_invalid(raw):
    from timesheet_app.dashboard import parse_dashboard_year

    today = date(2026, 12, 3)
    assert parse_dashboard_year(raw, [2019, 2020], today=today) == 2020


def test_dashboard_page_without_data_is_zeros(client):
    response = client.get("/dashboard/")
    assert response.status_code == 200
    assert response.context["year"] == date.today().year
    summary = response.context["summary"]
    assert summary.hours_worked == 0
    assert summary.target == 0
    assert summary.overtime == 0
    assert summary.leave_taken == 0
    assert summary.leave_left == summary.annual_leave_days
    content = response.content.decode()
    assert 'id="monthly-chart-data"' in content
    assert 'id="leave-chart-data"' in content
    assert 'id="monthly-chart"' in content
    assert 'id="leave-chart"' in content


def test_dashboard_empty_year_query_is_zeros(client):
    response = client.get("/dashboard/", {"year": "1990"})
    assert response.status_code == 200
    assert response.context["year"] == 1990
    assert response.context["summary"].hours_worked == 0
    assert response.context["summary"].target == 0
    assert response.context["summary"].overtime == 0


def test_dashboard_page_shows_known_numbers(client):
    _add_day(date(YEAR, 1, 5), office_working_hours=8, extra_time_working_hours=2)
    _add_day(date(YEAR, 1, 6), office_working_hours=0, vacation_hours=8)
    response = client.get("/dashboard/", {"year": str(YEAR)})
    assert response.status_code == 200
    summary = response.context["summary"]
    assert summary.hours_worked == 10
    assert summary.target == 16
    assert summary.overtime == -6
    assert summary.leave_taken == 1
    assert summary.leave_left == summary.annual_leave_days - 1
    assert response.context["monthly_chart"]["hours_worked"][0] == 10
    assert response.context["monthly_chart"]["targets"][0] == 16
    content = response.content.decode()
    assert 'id="monthly-chart-data"' in content
    assert "10" in content


def test_dashboard_invalid_year_still_renders(client):
    response = client.get("/dashboard/", {"year": "abc"})
    assert response.status_code == 200
    assert response.context["year"] == date.today().year


def test_home_and_navbar_link_to_the_dashboard(client):
    home = client.get("/").content.decode()
    assert 'href="/dashboard/"' in home
    assert "Dashboard" in home
