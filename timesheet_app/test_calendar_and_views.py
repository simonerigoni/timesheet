from calendar import monthrange
from datetime import date

import pytest
from django.test import Client

from timesheet_app.models import TimesheetDay, WorkingDay
from timesheet_app.utils import MonthCalendar, YearCalendar


def _seed_month(year, month, day_type="NWD"):
    last = monthrange(year, month)[1]
    for day in range(1, last + 1):
        TimesheetDay.objects.create(date=date(year, month, day), day_type=day_type)
        WorkingDay.objects.create(date=date(year, month, day), office_working_hours=0)


def _seed_year(year, day_type="NWD"):
    for month in range(1, 13):
        _seed_month(year, month, day_type=day_type)


@pytest.mark.django_db
def test_month_calendar_html_closes_table():
    _seed_month(2099, 1, day_type="NWD")
    html = MonthCalendar(2099, 1).format_month()
    assert html.strip().endswith("</table>")
    assert "</table" in html
    assert "<table" in html
    assert "calendar" in html


@pytest.mark.django_db
def test_year_calendar_html_closes_table():
    _seed_year(2099, day_type="NWD")
    html = YearCalendar(2099).format_year()
    assert html.strip().endswith("</table>")
    assert "<table" in html
    assert "2099" in html
    assert "/month/?month=2099-1" in html


@pytest.mark.django_db
def test_month_and_year_views_render(client: Client):
    _seed_year(2099, day_type="NWD")
    month_response = client.get("/month/?month=2099-1")
    assert month_response.status_code == 200
    assert b"</table>" in month_response.content
    year_response = client.get("/year/?year=2099")
    assert year_response.status_code == 200
    assert b"</table>" in year_response.content


@pytest.mark.django_db
def test_home_view_renders():
    response = Client().get("/")
    assert response.status_code == 200


@pytest.mark.django_db
def test_month_calendar_renders_when_there_are_no_days():
    html = MonthCalendar(2099, 1).format_month()
    assert html.strip().endswith("</table>")
    assert "January 2099" in html
    assert "1" in html


@pytest.mark.django_db
def test_year_calendar_renders_when_there_are_no_days():
    html = YearCalendar(2099).format_year()
    assert html.strip().endswith("</table>")
    assert "2099" in html
    assert "/month/?month=2099-1" in html


@pytest.mark.django_db
def test_month_and_year_views_render_when_there_are_no_days(client: Client):
    month_response = client.get("/month/?month=2099-1")
    assert month_response.status_code == 200
    assert b"</table>" in month_response.content
    assert b"January 2099" in month_response.content
    year_response = client.get("/year/?year=2099")
    assert year_response.status_code == 200
    assert b"</table>" in year_response.content
    assert b"2099" in year_response.content


CDN_LIBRARIES = (
    "https://cdn.jsdelivr.net/npm/bootstrap@4.5.0/dist/css/bootstrap.min.css",
    "https://cdn.jsdelivr.net/npm/jquery@3.5.1/dist/jquery.slim.min.js",
    "https://cdn.jsdelivr.net/npm/bootstrap@4.5.0/dist/js/bootstrap.bundle.min.js",
    "https://cdn.jsdelivr.net/npm/chart.js@2.9.3/dist/Chart.min.js",
    "https://cdn.jsdelivr.net/npm/bootstrap-select@1.13.14/dist/css/bootstrap-select.min.css",
    "https://cdn.jsdelivr.net/npm/bootstrap-select@1.13.14/dist/js/bootstrap-select.min.js",
)

VENDORED_STATIC = (
    "home/css/bootstrap.min.css",
    "home/jquery-3.5.1.slim.min.js",
    "home/popper.min.js",
    "home/js/bootstrap.bundle.min.js",
    "timesheet/js/Chart.min.js",
    "timesheet/js/bootstrap-select.min.js",
    "timesheet/css/bootstrap-select.min.css",
)


@pytest.mark.django_db
def test_pages_load_front_end_libraries_from_the_cdn(client: Client):
    html = client.get("/").content.decode()
    for url in CDN_LIBRARIES:
        assert url in html
        assert 'integrity="sha384-' in html
    assert html.count('crossorigin="anonymous"') >= len(CDN_LIBRARIES)
    assert "timesheet/css/styles.css" in html
    for path in VENDORED_STATIC:
        assert path not in html
