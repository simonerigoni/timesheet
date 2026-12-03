"""Characterization tests: they pin what the views do today, so the refactor cannot change it."""

from datetime import date

import pytest
from django.test import Client

from timesheet_app.models import Paycheck, TimesheetDay, WorkingDay

pytestmark = pytest.mark.django_db

YEAR = 2099  # far from the demo data and from the current year


def _add_day(day, day_type="WOD", **hours):
    """Create a TimesheetDay and its WorkingDay (office hours follow the day type by default)."""
    TimesheetDay.objects.create(date=day, day_type=day_type)
    hours.setdefault("office_working_hours", 8 if day_type == "WOD" else 0)
    return WorkingDay.objects.create(date=day, **hours)


def _add_year(client, year=YEAR):
    return client.post("/", {"year-input-add-delete": str(year), "year-button-add": "Add Year"})


def _report(client, years):
    """Post the report filter and return the template context."""
    response = client.post("/", {"year-button-filter": "Filter", "year-input-filter": years})
    assert response.status_code == 200
    return response.context


# --- home / report view -------------------------------------------------------------------


def test_home_without_data(client: Client):
    context = client.get("/").context
    assert context["years"] == []
    assert context["filter_year"] == []
    assert context["day_data"] == {
        "Working Day": (0, 0),
        "Non Working Day": (0, 0),
        "Total": (0, 0),
    }
    assert context["hour_data"]["Total"] == 0
    assert context["paycheck_data"] == {"Total": (1, 0, 0, 0, 0), "Average": (1, 0, 0, 0, 0)}


def test_add_year_creates_days_and_paychecks(client: Client):
    response = _add_year(client)
    assert response.status_code == 200
    assert response.context["years"] == [YEAR]
    assert TimesheetDay.objects.count() == 365
    assert WorkingDay.objects.count() == 365
    assert Paycheck.objects.count() == 12
    assert set(Paycheck.objects.values_list("date__day", flat=True)) == {27}
    assert sorted(Paycheck.objects.values_list("date__month", flat=True)) == list(range(1, 13))


def test_add_year_marks_weekends_and_holidays_as_non_working(client: Client):
    _add_year(client)
    monday = TimesheetDay.objects.get(date=date(YEAR, 1, 5))
    saturday = TimesheetDay.objects.get(date=date(YEAR, 1, 3))
    new_year = TimesheetDay.objects.get(date=date(YEAR, 1, 1))
    st_ambrose = TimesheetDay.objects.get(date=date(YEAR, 12, 7))
    assert monday.day_type == "WOD"
    assert {saturday.day_type, new_year.day_type, st_ambrose.day_type} == {"NWD"}
    assert WorkingDay.objects.get(date=monday.date).office_working_hours == 8
    assert WorkingDay.objects.get(date=saturday.date).office_working_hours == 0
    assert WorkingDay.objects.get(date=new_year.date).get_sum_hours() == 0


def test_add_year_twice_does_not_duplicate(client: Client):
    _add_year(client)
    _add_year(client)
    assert TimesheetDay.objects.count() == 365
    assert Paycheck.objects.count() == 12


@pytest.mark.parametrize("value", ["", "0"])
def test_add_year_ignores_empty_input(client: Client, value):
    client.post("/", {"year-input-add-delete": value, "year-button-add": "Add Year"})
    assert TimesheetDay.objects.count() == 0


def test_delete_year_removes_days_working_days_and_paychecks(client: Client):
    _add_year(client, YEAR)
    _add_year(client, YEAR + 1)
    client.post("/", {"year-input-add-delete": str(YEAR), "year-button-delete": "Delete Year"})
    assert TimesheetDay.objects.filter(date__year=YEAR).count() == 0
    assert WorkingDay.objects.filter(date__year=YEAR).count() == 0
    assert Paycheck.objects.filter(date__year=YEAR).count() == 0
    assert TimesheetDay.objects.filter(date__year=YEAR + 1).count() == 365
    assert Paycheck.objects.filter(date__year=YEAR + 1).count() == 12


def test_home_defaults_to_the_only_year(client: Client):
    _add_year(client)
    assert client.get("/").context["filter_year"] == [YEAR]


def test_home_defaults_to_the_current_year_when_present(client: Client):
    current = date.today().year
    _add_day(date(YEAR, 1, 1))
    _add_day(date(current, 1, 1))
    assert client.get("/").context["filter_year"] == [current]


def test_report_day_and_hour_numbers(client: Client):
    _add_day(date(YEAR, 1, 5))
    _add_day(date(YEAR, 1, 6), vacation_hours=8, office_working_hours=0)
    _add_day(date(YEAR, 1, 7), office_working_hours=6, par_hours=2, extra_time_working_hours=1)
    _add_day(date(YEAR, 1, 3), day_type="NWD")
    context = _report(client, [YEAR])
    assert context["filter_year"] == [YEAR]
    assert context["day_data"] == {
        "Working Day": (3, 24),
        "Non Working Day": (1, 8),
        "Total": (4, 32),
    }
    assert context["hour_data"] == {
        "Office Working Hours": 14,
        "Extra Time Working Hours": 1,
        "Vacation hours": 8,
        "PAR Hours": 2,
        "CIGO Hours": 0,
        "Mild Illness Hours": 0,
        "Sick Leave Hours": 0,
        "Generic Permit Hours": 0,
        "Smartworking Hours": 0,
        "Reduction of Working Hours": 0,
        "Total": 25,
    }
    # The chart data drops the Total entry.
    assert context["hour_data_labels"].startswith('["Office Working Hours"')
    assert context["hour_data_labels"].endswith('"Reduction of Working Hours"]')
    assert context["hour_data_data"] == "[14, 1, 8, 2, 0, 0, 0, 0, 0, 0]"


def test_report_paycheck_numbers_for_one_year(client: Client):
    january = Paycheck.objects.create(date=date(YEAR, 1, 27), gross_salary=2000, net_salary=1500)
    february = Paycheck.objects.create(date=date(YEAR, 2, 27), gross_salary=1000, net_salary=800.5)
    Paycheck.objects.create(date=date(YEAR, 3, 27))  # empty paychecks do not count in the average
    context = _report(client, [YEAR])
    assert context["paycheck_data"] == {
        january.id: (0, 1, 2000.0, 1500.0, 500.0),
        february.id: (0, 2, 1000.0, 800.5, 199.5),
        Paycheck.objects.get(date__month=3).id: (0, 3, 0.0, 0.0, 0.0),
        "Total": (1, 0, 3000.0, 2300.5, 699.5),
        "Average": (1, 0, 1500.0, 1150.25, 349.75),
    }
    assert context["paycheck_data_labels"] == "[1, 2, 3]"
    assert context["paycheck_data_data"] == "[1500.0, 800.5, 0.0]"


def test_report_paycheck_numbers_add_up_months_of_several_years(client: Client):
    Paycheck.objects.create(date=date(YEAR, 1, 27), gross_salary=2000, net_salary=1500)
    Paycheck.objects.create(date=date(YEAR + 1, 1, 27), gross_salary=2200, net_salary=1600)
    Paycheck.objects.create(date=date(YEAR + 1, 2, 27), gross_salary=100, net_salary=80)
    context = _report(client, [YEAR, YEAR + 1])
    assert context["filter_year"] == [YEAR, YEAR + 1]
    assert context["paycheck_data"] == {
        1: (2, 1, 4200.0, 3100.0, 1100.0),
        2: (2, 2, 100.0, 80.0, 20.0),
        "Total": (1, 0, 4300.0, 3180.0, 1120.0),
        "Average": (1, 0, 2150.0, 1590.0, 560.0),
    }
    assert context["paycheck_data_labels"] == "[1, 2]"


# --- month / year pages -------------------------------------------------------------------


# The calendar pages need a day for every date of the page (they fail on a month without data).


def test_month_view_navigation_links(client: Client):
    _add_year(client, 2020)
    context = client.get("/month/?month=2020-1").context
    assert (context["prev_month"], context["next_month"]) == ("month=2019-12", "month=2020-2")
    assert context["year"] == 2020
    context = client.get("/month/?month=2020-12").context
    assert (context["prev_month"], context["next_month"]) == ("month=2020-11", "month=2021-1")


def test_year_view_navigation_links(client: Client):
    _add_year(client, 2020)
    context = client.get("/year/?year=2020").context
    assert (context["prev_year"], context["next_year"]) == ("year=2019", "year=2021")


# --- edit one day / paycheck -------------------------------------------------------------


def test_timesheetday_edit_form_renders(client: Client):
    TimesheetDay.objects.create(date=date(YEAR, 1, 5))
    day = TimesheetDay.objects.get()
    assert client.get(f"/timesheetday/edit/{day.id}/").status_code == 200
    assert client.get("/timesheetday/edit/999999/").status_code == 404


def test_timesheetday_to_non_working_zeroes_the_hours(client: Client):
    _add_day(date(YEAR, 1, 5), extra_time_working_hours=2)
    day = TimesheetDay.objects.get()
    response = client.post(
        f"/timesheetday/edit/{day.id}/", {"day_type": "NWD", "date": "2099-01-05"}
    )
    assert response.status_code == 302
    assert response["Location"] == f"/year/?year={YEAR}"
    day.refresh_from_db()
    assert day.day_type == "NWD"
    assert WorkingDay.objects.get().get_sum_hours() == 0


def test_timesheetday_to_working_sets_office_hours_to_eight(client: Client):
    _add_day(date(YEAR, 1, 3), day_type="NWD")
    day = TimesheetDay.objects.get()
    client.post(f"/timesheetday/edit/{day.id}/", {"day_type": "WOD", "date": "2099-01-03"})
    assert WorkingDay.objects.get().office_working_hours == 8


def test_timesheetday_with_same_type_keeps_the_hours(client: Client):
    _add_day(date(YEAR, 1, 5), office_working_hours=6, par_hours=2)
    day = TimesheetDay.objects.get()
    client.post(f"/timesheetday/edit/{day.id}/", {"day_type": "WOD", "date": "2099-01-05"})
    working_day = WorkingDay.objects.get()
    assert (working_day.office_working_hours, working_day.par_hours) == (6, 2)


def _working_day_form(**changes):
    form = {
        "date": "2099-01-05",
        "office_working_hours": 8,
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
    form.update(changes)
    return form


def test_workingday_edit_saves_and_goes_back_to_the_month(client: Client):
    working_day = _add_day(date(YEAR, 1, 5))
    form = _working_day_form(
        office_working_hours=4, smartworking_hours=4, extra_time_working_hours=1
    )
    response = client.post(f"/workingday/edit/{working_day.id}/", form)
    assert response.status_code == 302
    assert response["Location"] == f"/month/?month={YEAR}-1"
    working_day.refresh_from_db()
    assert (working_day.office_working_hours, working_day.smartworking_hours) == (4, 4)
    assert working_day.extra_time_working_hours == 1


def test_workingday_edit_rejects_hours_that_do_not_add_up_to_eight(client: Client):
    working_day = _add_day(date(YEAR, 1, 5))
    response = client.post(
        f"/workingday/edit/{working_day.id}/", _working_day_form(office_working_hours=5)
    )
    assert response.status_code == 200
    assert b"must add up to 8" in response.content
    working_day.refresh_from_db()
    assert working_day.office_working_hours == 8


def test_paycheck_edit_saves_and_goes_home(client: Client):
    paycheck = Paycheck.objects.create(date=date(YEAR, 1, 27))
    response = client.post(
        f"/paycheck/edit/{paycheck.id}/",
        {"date": "2099-01-27", "gross_salary": "2000", "net_salary": "1500.5"},
    )
    assert response.status_code == 302
    assert response["Location"] == "/"
    paycheck.refresh_from_db()
    assert (paycheck.gross_salary, paycheck.net_salary) == (2000.0, 1500.5)
    assert client.get(f"/paycheck/edit/{paycheck.id}/").status_code == 200
    assert client.get("/paycheck/edit/999999/").status_code == 404


# --- massive edit -------------------------------------------------------------------------


def _massive_edit(client, start="2099-01-05", end="2099-01-11", **choice):
    return client.post(
        "/massive_edit/", {"start-date-input": start, "end-date-input": end, **choice}
    )


@pytest.fixture
def week():
    """Mon 5 Jan 2099 ... Sun 11 Jan 2099: five working days and a weekend."""
    for number in range(5, 10):
        _add_day(date(YEAR, 1, number))
    _add_day(date(YEAR, 1, 10), day_type="NWD")
    _add_day(date(YEAR, 1, 11), day_type="NWD")


def test_massive_edit_first_step_asks_for_the_kind_of_day(client: Client):
    response = client.get("/massive_edit/")
    assert response.status_code == 200
    assert (response.context["type_day"], response.context["submitted"]) == (0, 0)
    assert response.context["init_start_date_input"] == date.today().isoformat()
    assert response.context["init_end_date_input"] == date.today().isoformat()


@pytest.mark.parametrize(("choice", "type_day"), [("Timesheet Day", 1), ("Working Day", 2)])
def test_massive_edit_second_step_depends_on_the_kind_of_day(client: Client, choice, type_day):
    response = client.post("/massive_edit/", {"type-input-filter": choice})
    assert response.context["type_day"] == type_day


def test_massive_edit_day_type_to_non_working(client: Client, week):
    response = _massive_edit(client, **{"timesheet-day-input": "Non Working Day"})
    assert response.context["submitted"] == 1
    assert TimesheetDay.objects.filter(day_type="NWD").count() == 7
    assert WorkingDay.objects.filter(office_working_hours=0).count() == 7


def test_massive_edit_day_type_to_working(client: Client, week):
    _massive_edit(client, **{"timesheet-day-input": "Working Day"})
    assert TimesheetDay.objects.filter(day_type="WOD").count() == 7
    assert WorkingDay.objects.filter(office_working_hours=8).count() == 7


def test_massive_edit_only_touches_days_in_the_range(client: Client, week):
    _massive_edit(client, end="2099-01-06", **{"timesheet-day-input": "Non Working Day"})
    assert TimesheetDay.objects.filter(day_type="NWD").count() == 4  # 2 edited + the weekend


@pytest.mark.parametrize(
    ("choice", "field"),
    [
        ("Working Hours", "office_working_hours"),
        ("Vacation Hours", "vacation_hours"),
        ("PAR Hours", "par_hours"),
        ("CIGO Hours", "cigo_hours"),
        ("Mild Illness Hours", "mild_illness_hours"),
        ("Sick Leave Hours", "sick_leave_hours"),
        ("Generic Permit Hours", "generic_permit_hours"),
        ("Smartworking Hours", "smartworking_hours"),
        ("Reduction of Working Hours", "reduction_working_hours"),
    ],
)
def test_massive_edit_hours_type_applies_to_working_days_only(client: Client, week, choice, field):
    response = _massive_edit(client, **{"working-day-input": choice})
    assert response.context["submitted"] == 1
    for working_day in WorkingDay.objects.filter(date__day__lte=9):
        assert getattr(working_day, field) == 8
        assert working_day.get_sum_hours() == 8
    weekend = WorkingDay.objects.filter(date__day__gte=10)
    assert all(day.get_sum_hours() == 0 for day in weekend)


def test_massive_edit_with_an_end_before_the_start_shows_an_error(client: Client, week):
    response = _massive_edit(
        client, start="2099-01-11", end="2099-01-05", **{"timesheet-day-input": "Non Working Day"}
    )
    assert response.context["submitted"] == 2
    assert TimesheetDay.objects.filter(day_type="NWD").count() == 2


def test_massive_edit_with_an_invalid_date_shows_an_error(client: Client, week):
    response = _massive_edit(client, start="05/01/2099", **{"timesheet-day-input": "Working Day"})
    assert response.status_code == 200
    assert response.context["submitted"] == 2


def test_massive_edit_without_a_choice_goes_back_to_the_first_step(client: Client):
    response = client.post("/massive_edit/", {"type-input-filter": ""})
    assert response.status_code == 200
    assert response.context["type_day"] == 0
