from django.apps import AppConfig


class TimesheetConfig(AppConfig):
    name = "timesheet_app"
    # Keep the old app label: the database tables (timesheet_*) and the migration history
    # of existing databases are named after it.
    label = "timesheet"
