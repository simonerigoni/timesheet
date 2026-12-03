from io import StringIO

import pytest
from django.core.management import call_command

from timesheet_app.models import Paycheck, TimesheetDay, WorkingDay

pytestmark = pytest.mark.django_db


def _seed(*options):
    out = StringIO()
    call_command("seed_demo_data", *options, stdout=out)
    return out.getvalue()


def _snapshot():
    return (
        list(TimesheetDay.objects.order_by("date").values_list("date", "day_type")),
        # The ids are left out: they change when the rows are created again.
        [
            {name: value for name, value in row.items() if name != "id"}
            for row in WorkingDay.objects.order_by("date").values()
        ],
        list(Paycheck.objects.order_by("date").values_list("date", "gross_salary", "net_salary")),
    )


def test_seeds_two_years_of_days_and_paychecks():
    _seed()
    assert TimesheetDay.objects.count() == 731  # 2019 and the leap year 2020
    assert WorkingDay.objects.count() == 731
    assert Paycheck.objects.count() == 24
    assert set(TimesheetDay.objects.dates("date", "year").values_list("date__year", flat=True)) == {
        2019,
        2020,
    }


def test_hours_match_the_day_types():
    _seed()
    non_working_dates = TimesheetDay.objects.filter(day_type="NWD").values_list("date", flat=True)
    for working_day in WorkingDay.objects.all():
        expected = 0 if working_day.date in set(non_working_dates) else 8
        assert working_day.get_sum_hours() == expected


def test_has_some_time_off_and_money():
    _seed()
    assert WorkingDay.objects.filter(vacation_hours=8).exists()
    assert WorkingDay.objects.filter(par_hours=8).exists()
    assert WorkingDay.objects.filter(sick_leave_hours=8).exists()
    assert WorkingDay.objects.filter(smartworking_hours=8).exists()
    for paycheck in Paycheck.objects.all():
        assert 0 < paycheck.net_salary < paycheck.gross_salary


def test_running_it_again_keeps_the_existing_data():
    _seed()
    Paycheck.objects.filter(date__year=2019, date__month=1).update(gross_salary=1.0)
    before = _snapshot()
    assert "already has data" in _seed()
    assert _snapshot() == before


def test_reset_rebuilds_the_same_demo_data():
    _seed()
    expected = _snapshot()
    Paycheck.objects.all().update(gross_salary=1.0)
    TimesheetDay.objects.filter(date__year=2020).delete()
    _seed("--reset")
    assert _snapshot() == expected
