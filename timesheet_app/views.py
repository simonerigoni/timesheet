import calendar
import json
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views import generic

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


def massive_edit(request):
    init_start_date_input = date.today().strftime("%Y-%m-%d")
    init_end_date_input = date.today().strftime("%Y-%m-%d")
    submitted = 0
    type_day = 0
    if request.method == "POST":
        if "Timesheet Day" in request.POST.get("type-input-filter", ""):
            type_day = 1
            pass
        elif "Working Day" in request.POST.get("type-input-filter", ""):
            type_day = 2
        else:
            start_date = datetime.strptime(request.POST["start-date-input"], "%Y-%m-%d").date()
            end_date = datetime.strptime(request.POST["end-date-input"], "%Y-%m-%d").date()
            # print(start_date)
            # print(end_date)
            timesheetdays = TimesheetDay.objects.filter(date__range=[start_date, end_date])
            workingdays = WorkingDay.objects.filter(date__range=[start_date, end_date])
            if start_date <= end_date:
                if ("Non Working Day" in request.POST.get("timesheet-day-input", "")) or (
                    "Working Day" in request.POST.get("timesheet-day-input", "")
                ):
                    for timesheetday in timesheetdays:
                        workingday = workingdays.filter(date=timesheetday.date).first()
                        if workingday is None:
                            continue
                        if "Non Working Day" in request.POST.get("timesheet-day-input", ""):
                            timesheetday.day_type = "NWD"
                            workingday.set_zero_hours()
                        else:
                            timesheetday.day_type = "WOD"
                            workingday.office_working_hours = 8
                        workingday.save()
                        timesheetday.save()
                        # print(workingday.date)
                    submitted = 1
                elif (
                    ("Working Hours" in request.POST.get("working-day-input", ""))
                    or ("Vacation Hours" in request.POST.get("working-day-input", ""))
                    or ("PAR Hours" in request.POST.get("working-day-input", ""))
                    or ("CIGO Hours" in request.POST.get("working-day-input", ""))
                    or ("Mild Illness Hours" in request.POST.get("working-day-input", ""))
                    or ("Sick Leave Hours" in request.POST.get("working-day-input", ""))
                    or ("Generic Permit Hours" in request.POST.get("working-day-input", ""))
                    or ("Smartworking Hours" in request.POST.get("working-day-input", ""))
                    or ("Reduction of Working Hours" in request.POST.get("working-day-input", ""))
                ):
                    for workingday in workingdays:
                        timesheetday = timesheetdays.filter(date=workingday.date).first()
                        if timesheetday is None:
                            continue
                        if timesheetday.day_type == "WOD":
                            workingday.set_zero_hours()
                            if "Working Hours" in request.POST.get("working-day-input", ""):
                                workingday.office_working_hours = 8
                            elif "Vacation Hours" in request.POST.get("working-day-input", ""):
                                workingday.vacation_hours = 8
                            elif "PAR Hours" in request.POST.get("working-day-input", ""):
                                workingday.par_hours = 8
                            elif "CIGO Hours" in request.POST.get("working-day-input", ""):
                                workingday.cigo_hours = 8
                            elif "Mild Illness Hours" in request.POST.get("working-day-input", ""):
                                workingday.mild_illness_hours = 8
                            elif "Sick Leave Hours" in request.POST.get("working-day-input", ""):
                                workingday.sick_leave_hours = 8
                            elif "Generic Permit Hours" in request.POST.get(
                                "working-day-input", ""
                            ):
                                workingday.generic_permit_hours = 8
                            elif "Smartworking Hours" in request.POST.get("working-day-input", ""):
                                workingday.smartworking_hours = 8
                            else:  #'Reduction of Working Hours' in request.POST.get('working-day-input', ''):
                                workingday.reduction_working_hours = 8
                            workingday.save()
                            # print(workingday.date)
                    submitted = 1
            else:
                submitted = 2
    # if paycheck_id:
    #     paycheck = get_object_or_404(Paycheck, pk = paycheck_id)
    # else:
    #     paycheck = Paycheck()

    # form = PaycheckForm(request.POST or None, instance = paycheck)
    # if request.POST and form.is_valid():
    #     form.save()
    #     return HttpResponseRedirect('/')

    return render(
        request,
        "timesheet/massive_edit.html",
        {
            "type_day": type_day,
            "submitted": submitted,
            "init_start_date_input": init_start_date_input,
            "init_end_date_input": init_end_date_input,
        },
    )
