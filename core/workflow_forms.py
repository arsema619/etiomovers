from django import forms

from .models import Booking, EmployeeAllowance, EmployeeRecord


class EmployeeRecordForm(forms.ModelForm):
    class Meta:
        model = EmployeeRecord
        fields = (
            "employment_type",
            "start_date",
            "end_date",
            "is_active",
            "notes",
        )
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "End date cannot be earlier than start date.")
        return cleaned


class EmployeeAllowanceForm(forms.ModelForm):
    class Meta:
        model = EmployeeAllowance
        fields = (
            "employee",
            "amount",
            "advance_paid",
            "allowance_date",
            "description",
            "period_start",
            "period_end",
            "notes",
        )
        widgets = {
            "allowance_date": forms.DateInput(attrs={"type": "date"}),
            "period_start": forms.DateInput(attrs={"type": "date"}),
            "period_end": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = (
            EmployeeRecord.objects.filter(
                is_active=True,
                user__profile__role="employee",
            )
            .select_related("user")
            .order_by("user__username")
        )

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("period_start")
        end = cleaned.get("period_end")
        if start and end and end < start:
            self.add_error("period_end", "Period end cannot be earlier than period start.")
        amount = cleaned.get("amount")
        if amount is not None and amount <= 0:
            self.add_error("amount", "Allowance amount must be greater than zero.")
        return cleaned


class BookingAssignmentForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ("assigned_employees",)
        widgets = {
            "assigned_employees": forms.CheckboxSelectMultiple(),
        }
        help_texts = {
            "assigned_employees": "Select the employees assigned to this moving job.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_employees"].queryset = (
            EmployeeRecord.objects.filter(
                is_active=True,
                user__profile__role="employee",
            )
            .select_related("user")
            .order_by("user__username")
        )
