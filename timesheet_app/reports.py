"""The numbers of the report page: days, hours and paychecks of the selected years."""

from django.conf import settings
from django.db.models import Sum

from .models import Paycheck, TimesheetDay, WorkingDay

# Label shown in the report -> WorkingDay field, in the order of the report.
HOUR_FIELDS = {
    "Office Working Hours": "office_working_hours",
    "Extra Time Working Hours": "extra_time_working_hours",
    "Vacation hours": "vacation_hours",
    "PAR Hours": "par_hours",
    "CIGO Hours": "cigo_hours",
    "Mild Illness Hours": "mild_illness_hours",
    "Sick Leave Hours": "sick_leave_hours",
    "Generic Permit Hours": "generic_permit_hours",
    "Smartworking Hours": "smartworking_hours",
    "Reduction of Working Hours": "reduction_working_hours",
}


def get_years() -> list[int]:
    """The years that have days, oldest first."""
    return [day.year for day in TimesheetDay.objects.dates("date", "year")]


def get_day_data(years: list[int]) -> dict[str, tuple[int, int]]:
    """Number of days and of hours (daily hours per day) by day type, plus the total."""
    days = TimesheetDay.objects.filter(date__year__in=years)
    working = days.filter(day_type="WOD").count()
    non_working = days.exclude(day_type="WOD").count()
    hours = settings.TIMESHEET_DEFAULT_DAILY_HOURS
    return {
        "Working Day": (working, working * hours),
        "Non Working Day": (non_working, non_working * hours),
        "Total": (working + non_working, (working + non_working) * hours),
    }


def get_hour_data(years: list[int]) -> dict[str, int]:
    """Hours by hours type, plus the total."""
    sums = WorkingDay.objects.filter(date__year__in=years).aggregate(
        **{field: Sum(field, default=0) for field in HOUR_FIELDS.values()}
    )
    hour_data = {label: sums[field] for label, field in HOUR_FIELDS.items()}
    hour_data["Total"] = sum(hour_data.values())
    return hour_data


def get_paycheck_data(years: list[int]) -> dict[int | str, tuple]:
    """Paychecks of the years as rows of (kind, month, gross, net, difference).

    The kind tells the template what the row is: 0 is one paycheck (keyed by its id, the template
    links it to its edit page), 2 is a month added up over several years (keyed by the month) and
    1 is the "Total" or "Average" row. Paychecks without money are left out of both.
    """
    paychecks = Paycheck.objects.filter(date__year__in=years).order_by("date__month", "id")
    rows: dict[int | str, tuple]
    if len(years) > 1:
        rows = _add_up_months(paychecks)
    else:
        rows = {
            paycheck.id: (
                0,
                paycheck.date.month,
                paycheck.gross_salary,
                paycheck.net_salary,
                paycheck.difference_gross_net_salary,
            )
            for paycheck in paychecks
        }

    paid_rows = [row for row in rows.values() if row[2] + row[3] + row[4] != 0]
    gross = sum(row[2] for row in paid_rows)
    net = sum(row[3] for row in paid_rows)
    difference = sum(row[4] for row in paid_rows)
    count = len(paid_rows) or 1  # no paid rows: the average is 0 instead of a division by zero
    rows["Total"] = (1, 0, round(gross, 2), round(net, 2), round(difference, 2))
    rows["Average"] = (
        1,
        0,
        round(gross / count, 2),
        round(net / count, 2),
        round(difference / count, 2),
    )
    return rows


def _add_up_months(paychecks) -> dict[int | str, tuple]:
    """Add up the paychecks of the same month, whatever their year."""
    sums: dict[int, tuple[float, float, float]] = {}
    for paycheck in paychecks:
        gross, net, difference = sums.get(paycheck.date.month, (0, 0, 0))
        sums[paycheck.date.month] = (
            gross + paycheck.gross_salary,
            net + paycheck.net_salary,
            difference + paycheck.difference_gross_net_salary,
        )
    return {
        month: (2, month, round(gross, 2), round(net, 2), round(difference, 2))
        for month, (gross, net, difference) in sums.items()
    }
