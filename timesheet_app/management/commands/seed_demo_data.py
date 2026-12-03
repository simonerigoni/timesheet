"""Fill the database with demo data: two years of days and paychecks.

    uv run python manage.py seed_demo_data            # only when the database has no days yet
    uv run python manage.py seed_demo_data --reset    # delete the days and paychecks first

The data is always the same (nothing is random) and made up, so it is safe to share.
"""

from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from timesheet_app.bulk_edit import set_hours_type
from timesheet_app.models import Paycheck, TimesheetDay, WorkingDay
from timesheet_app.years import create_year

DEMO_YEARS = (2019, 2020)

# Demo paychecks: the gross salary of the first demo year, how much it grows each year and the
# share left after taxes.
FIRST_YEAR_GROSS_SALARY = 2400.0
YEARLY_RAISE = 100.0
NET_SHARE = 0.75


def _add_days_off(year: int) -> None:
    """Holidays, a few PAR days (paid leave), one sick day, one permit day and two smartworking weeks."""
    set_hours_type(date(year, 8, 10), date(year, 8, 21), "vacation_hours")
    set_hours_type(date(year, 12, 23), date(year, 12, 31), "vacation_hours")
    set_hours_type(date(year, 5, 6), date(year, 5, 6), "par_hours")
    set_hours_type(date(year, 6, 17), date(year, 6, 17), "par_hours")
    set_hours_type(date(year, 9, 9), date(year, 9, 9), "par_hours")
    set_hours_type(date(year, 2, 3), date(year, 2, 14), "smartworking_hours")
    set_hours_type(date(year, 3, 11), date(year, 3, 11), "sick_leave_hours")
    set_hours_type(date(year, 10, 14), date(year, 10, 14), "generic_permit_hours")


def _add_paychecks_money(year: int) -> None:
    gross_salary = FIRST_YEAR_GROSS_SALARY + YEARLY_RAISE * (year - DEMO_YEARS[0])
    for paycheck in Paycheck.objects.filter(date__year=year):
        paycheck.gross_salary = gross_salary
        paycheck.net_salary = round(gross_salary * NET_SHARE, 2)
        paycheck.save()


class Command(BaseCommand):
    help = "Create demo days, working days and paychecks (2019 and 2020)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete the existing days and paychecks first.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            for model in (TimesheetDay, WorkingDay, Paycheck):
                model.objects.all().delete()
        elif TimesheetDay.objects.exists():
            self.stdout.write("The database already has data. Use --reset to replace it.")
            return

        for year in DEMO_YEARS:
            create_year(year)
            _add_days_off(year)
            _add_paychecks_money(year)
        self.stdout.write(
            self.style.SUCCESS(f"Demo data created for {', '.join(map(str, DEMO_YEARS))}.")
        )
