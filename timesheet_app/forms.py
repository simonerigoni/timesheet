from typing import cast

from django.conf import settings
from django.forms import DateField, DateInput, ModelForm

from .models import Paycheck, TimesheetDay, WorkingDay


class TimesheetDayForm(ModelForm):
    class Meta:
        model = TimesheetDay
        # datetime-local is a HTML5 input type, format to make date time show on fields
        widgets = {
            "date": DateInput(attrs={"type": "date-local"}, format="%Y-%m-%d"),
        }
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # input_formats parses HTML5 datetime-local input to datetime field
        date_field = cast(DateField, self.fields["date"])
        date_field.input_formats = ("%Y-%m-%d",)
        date_field.widget.attrs["readonly"] = True


class WorkingDayForm(ModelForm):
    class Meta:
        model = WorkingDay
        # datetime-local is a HTML5 input type, format to make date time show on fields
        widgets = {
            "date": DateInput(attrs={"type": "date-local"}, format="%Y-%m-%d"),
        }
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # input_formats parses HTML5 datetime-local input to datetime field
        date_field = cast(DateField, self.fields["date"])
        date_field.input_formats = ("%Y-%m-%d",)
        date_field.widget.attrs["readonly"] = True

    def clean(self):
        cleaned_data = super().clean()

        try:
            hours_sum = (
                cleaned_data["office_working_hours"]
                + cleaned_data["vacation_hours"]
                + cleaned_data["par_hours"]
                + cleaned_data["cigo_hours"]
                + cleaned_data["mild_illness_hours"]
                + cleaned_data["sick_leave_hours"]
                + cleaned_data["generic_permit_hours"]
                + cleaned_data["smartworking_hours"]
                + cleaned_data["reduction_working_hours"]
            )
        except KeyError:
            pass
        else:
            daily_hours = settings.TIMESHEET_DEFAULT_DAILY_HOURS
            if hours_sum != daily_hours:
                self.add_error(
                    None,
                    (
                        f"Non Extra Time Working Hours must add up to {daily_hours}, they currently add up to {hours_sum}"
                    ),
                )

        return cleaned_data


class PaycheckForm(ModelForm):
    class Meta:
        model = Paycheck
        # datetime-local is a HTML5 input type, format to make date time show on fields
        widgets = {
            "date": DateInput(attrs={"type": "date-local"}, format="%Y-%m-%d"),
        }
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # input_formats parses HTML5 datetime-local input to datetime field
        date_field = cast(DateField, self.fields["date"])
        date_field.input_formats = ("%Y-%m-%d",)
        date_field.widget.attrs["readonly"] = True
