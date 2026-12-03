"""URL configuration for timesheet_project.

See https://docs.djangoproject.com/en/6.1/topics/http/urls/
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

import timesheet_app.views

urlpatterns = [
    path("admin/", admin.site.urls),
    # path('',  home.views.welcome, name = 'home'),
    # path('hello_world/',  hello_world.views.hello_world, name = 'hello_world'),
    path("", timesheet_app.views.timesheet, name="home"),
    path("month/", timesheet_app.views.MonthView.as_view(), name="month"),
    path("year/", timesheet_app.views.YearView.as_view(), name="year"),
    path(
        "timesheetday/edit/<int:timesheetday_id>/",
        timesheet_app.views.timesheetday,
        name="timesheetday_edit",
    ),
    path(
        "workingday/edit/<int:workingday_id>/",
        timesheet_app.views.workingday,
        name="workingday_edit",
    ),
    path("paycheck/edit/<int:paycheck_id>/", timesheet_app.views.paycheck, name="paycheck_edit"),
    path("massive_edit/", timesheet_app.views.massive_edit, name="massive_edit"),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
