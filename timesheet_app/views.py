import calendar
import json
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views import generic

from .bulk_edit import DAY_TYPES, HOURS_FIELDS, set_day_type, set_hours_type
from .dashboard import parse_dashboard_year, year_dashboard
from .forms import PaycheckForm, TimesheetDayForm, WorkingDayForm
from .models import Paycheck, TimesheetDay, WorkingDay
from .reports import get_day_data, get_hour_data, get_paycheck_data, get_years
from .utils import MonthCalendar, YearCalendar
from .years import create_year, delete_year


def _url(name, **query):
    """The url of a view with a query string, for example /month/?month=2020-1."""
    return f"{reverse(name)}?{urlencode(query)}"


def get_date(req):
    """First day of the month or year in a "2020-4" or "2020" request value, today if empty."""
    if req:
        if "-" in req:
            year, month = (int(x) for x in req.split("-"))
            return date(year, month, day=1)
        else:
            year = int(req)
            return date(year, month=1, day=1)
    else:
        return date.today()


def _month_query(d):
    """The query string that opens the month page of the date, for example month=2020-4."""
    return urlencode({"month": f"{d.year}-{d.month}"})


def prev_month(d):
    last_day_of_previous_month = d.replace(day=1) - timedelta(days=1)
    return _month_query(last_day_of_previous_month)


def next_month(d):
    last_day = d.replace(day=calendar.monthrange(d.year, d.month)[1])
    return _month_query(last_day + timedelta(days=1))


def prev_year(d):
    return urlencode({"year": d.year - 1})


def next_year(d):
    return urlencode({"year": d.year + 1})


def _parse_year(text):
    """The year typed in the add/delete box, 0 when it is empty or not a valid year."""
    if text.isdecimal() and int(text) <= date.max.year:
        return int(text)
    return 0


def _default_filter_year(years):
    """The report starts on the current year, or on the oldest one if there is no current year."""
    if not years:
        return []
    this_year = datetime.now().year
    return [this_year] if this_year in years else [years[0]]


def _chart_context(hour_data, paycheck_data):
    """Values for the two charts, as json. The Total and Average rows are not charted."""
    charted_hours = {label: hours for label, hours in hour_data.items() if label != "Total"}
    paychecks = [row for key, row in paycheck_data.items() if key not in ("Total", "Average")]
    return {
        "hour_data_labels": json.dumps(list(charted_hours)),
        "hour_data_data": json.dumps(list(charted_hours.values())),
        "paycheck_data_labels": json.dumps([row[1] for row in paychecks]),  # the month
        "paycheck_data_data": json.dumps([row[3] for row in paychecks]),  # the net salary
    }


def timesheet(request):
    """Home page: the years, add/delete a year and the report of the selected years."""
    years = get_years()
    filter_year = _default_filter_year(years)

    if request.method == "POST":
        if "year-button-filter" in request.POST:
            filter_year = [int(y) for y in request.POST.getlist("year-input-filter")]
        else:
            year = _parse_year(request.POST.get("year-input-add-delete", ""))
            if year and "year-button-delete" in request.POST:
                delete_year(year)
            elif year and "year-button-add" in request.POST and year not in years:
                create_year(year)

    hour_data = get_hour_data(filter_year)
    paycheck_data = get_paycheck_data(filter_year)
    return render(
        request,
        template_name="timesheet/timesheet.html",
        context={
            "filter_year": filter_year,
            "years": get_years(),
            "day_data": get_day_data(filter_year),
            "hour_data": hour_data,
            "paycheck_data": paycheck_data,
            **_chart_context(hour_data, paycheck_data),
        },
    )


class MonthView(generic.ListView):
    model = TimesheetDay
    template_name = "timesheet/month.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        d = get_date(self.request.GET.get("month", None))
        cal = MonthCalendar(d.year, d.month)
        html_cal = cal.format_month(with_year=True)
        context["calendar"] = mark_safe(html_cal)
        context["year"] = d.year
        context["prev_month"] = prev_month(d)
        context["next_month"] = next_month(d)
        return context


class YearView(generic.ListView):
    model = TimesheetDay
    template_name = "timesheet/year.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        d = get_date(self.request.GET.get("year", None))
        cal = YearCalendar(d.year)
        html_cal = cal.format_year()
        context["calendar"] = mark_safe(html_cal)
        context["prev_year"] = prev_year(d)
        context["next_year"] = next_year(d)
        return context


def dashboard(request):
    """Hours versus target, overtime and leave left for a selected year."""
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
                "labels": [calendar.month_abbr[month.month] for month in summary.months],
                "hours_worked": [month.hours_worked for month in summary.months],
                "targets": [month.target for month in summary.months],
            },
            "leave_chart": {
                "taken": summary.leave_taken,
                "left": max(summary.leave_left, 0),
            },
        },
    )


def timesheetday(request, timesheetday_id):
    """Edit the type of a day. Changing it also resets the hours of that day."""
    day = get_object_or_404(TimesheetDay, pk=timesheetday_id)
    previous_day_type = day.day_type

    form = TimesheetDayForm(request.POST or None, instance=day)
    if request.POST and form.is_valid():
        day = form.save()
        if day.day_type != previous_day_type:
            working_day = WorkingDay.objects.filter(date=day.date).first()
            if working_day is not None:
                working_day.reset_for_day_type(day.day_type)
                working_day.save()
        return redirect(_url("year", year=day.get_year()))

    return render(request, "timesheet/form.html", {"form": form})


def workingday(request, workingday_id):
    """Edit the hours of a day, then go back to its month."""
    day = get_object_or_404(WorkingDay, pk=workingday_id)

    form = WorkingDayForm(request.POST or None, instance=day)
    if request.POST and form.is_valid():
        day = form.save()
        return redirect(_url("month", month=f"{day.get_year()}-{day.get_month()}"))

    return render(request, "timesheet/form.html", {"form": form})


def paycheck(request, paycheck_id):
    """Edit a paycheck (and attach its payslip), then go back home."""
    paycheck = get_object_or_404(Paycheck, pk=paycheck_id)

    form = PaycheckForm(request.POST or None, request.FILES or None, instance=paycheck)
    if request.POST and form.is_valid():
        form.save()
        return redirect("home")

    return render(request, "timesheet/form.html", {"form": form})


# What the massive edit page shows: first the kind of day to edit, then the dates and the change.
CHOOSE_KIND_OF_DAY, EDIT_TIMESHEET_DAYS, EDIT_WORKING_DAYS = 0, 1, 2
KINDS_OF_DAY = {"Timesheet Day": EDIT_TIMESHEET_DAYS, "Working Day": EDIT_WORKING_DAYS}
# The message of the page: nothing, "Edit submitted successfully" or "Error".
NOT_SUBMITTED, SUBMITTED, FAILED = 0, 1, 2


def _apply_massive_edit(post):
    """Apply the submitted change to the date range and return what the page should say."""
    try:
        start = datetime.strptime(post.get("start-date-input", ""), "%Y-%m-%d").date()
        end = datetime.strptime(post.get("end-date-input", ""), "%Y-%m-%d").date()
    except ValueError:
        return FAILED
    if start > end:
        return FAILED

    day_type = DAY_TYPES.get(post.get("timesheet-day-input", ""))
    hours_field = HOURS_FIELDS.get(post.get("working-day-input", ""))
    if day_type:
        set_day_type(start, end, day_type)
    elif hours_field:
        set_hours_type(start, end, hours_field)
    else:
        return NOT_SUBMITTED
    return SUBMITTED


def massive_edit(request):
    """Change many days at once, in two steps: the kind of day, then the dates and the change."""
    today = date.today().isoformat()
    context = {
        "type_day": CHOOSE_KIND_OF_DAY,
        "submitted": NOT_SUBMITTED,
        "init_start_date_input": today,
        "init_end_date_input": today,
    }
    if request.method == "POST":
        if "start-date-input" in request.POST:  # second step
            context["submitted"] = _apply_massive_edit(request.POST)
        else:  # first step
            kind_of_day = request.POST.get("type-input-filter", "")
            context["type_day"] = KINDS_OF_DAY.get(kind_of_day, CHOOSE_KIND_OF_DAY)

    return render(request, "timesheet/massive_edit.html", context)
