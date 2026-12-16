
from django import forms

from .models import EmployeeExpense, EmployeeRecord


class EmployeeExpenseForm(forms.ModelForm):

    class Meta:
        model = EmployeeExpense

        fields = (
            "employee",
            "expense_date",
            "category",
            "amount",
            "description",
            "receipt",
        )

        widgets = {
            "expense_date": forms.DateInput(
                attrs={"type": "date"}
            ),
            "description": forms.Textarea(
                attrs={"rows": 3}
            ),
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

    def clean_amount(self):
        amount = self.cleaned_data["amount"]

        if amount <= 0:
            raise forms.ValidationError(
                "Amount must be greater than zero."
            )

        return amount
