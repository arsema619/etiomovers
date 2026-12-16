
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .employee_expense_forms import EmployeeExpenseForm

from .models import (
    Booking,
    EmployeeExpense,
    Expense,
    DailyCarRental,
    Profile,
)


def _role(user):
    if user.is_superuser:
        return "admin"

    role = Profile.objects.filter(
        user=user
    ).values_list(
        "role", flat=True
    ).first()

    return str(role or "").strip().lower()


def _forbidden():
    return HttpResponseForbidden(
        "You do not have permission to access this page."
    )


def _page(request, template, context=None):
    data = context or {}
    data["role"] = _role(request.user)

    return render(request, template, data)


@login_required
def employee_expense_list(request):

    role = _role(request.user)

    if role not in ("admin", "supervisor", "employee"):
        return _forbidden()

    expenses = EmployeeExpense.objects.select_related(
        "employee__user",
        "recorded_by",
        "reviewed_by",
        "approved_by",
        "paid_by",
    )

    # Employees can see only their own records.
    if role == "employee":
        expenses = expenses.filter(
            employee__user=request.user
        )

    status = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()
    date_value = request.GET.get("date", "").strip()

    valid_statuses = {
        choice[0]
        for choice in EmployeeExpense.STATUS_CHOICES
    }

    if status in valid_statuses:
        expenses = expenses.filter(status=status)

    if query:
        expenses = expenses.filter(
            Q(employee__user__username__icontains=query)
            | Q(employee__user__first_name__icontains=query)
            | Q(employee__user__last_name__icontains=query)
            | Q(description__icontains=query)
        )

    selected_date = (
        parse_date(date_value)
        if date_value
        else None
    )

    if selected_date:
        expenses = expenses.filter(
            expense_date=selected_date
        )

    return _page(
        request,
        "employee_expense_list.html",
        {
            "expenses": expenses.order_by(
                "-expense_date",
                "-id",
            ),
            "selected_status": status,
            "search": query,
            "selected_date": date_value,
            "status_choices": EmployeeExpense.STATUS_CHOICES,
            "can_record": role in ("admin", "supervisor"),
        },
    )


@login_required
def employee_expense_create(request):

    if _role(request.user) not in ("admin", "supervisor"):
        return _forbidden()

    if request.method == "POST":

        form = EmployeeExpenseForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            expense = form.save(commit=False)

            expense.recorded_by = request.user
            expense.status = "pending_review"

            expense.save()

            messages.success(
                request,
                "Employee expense recorded and sent for supervisor review.",
            )

            return redirect("employee_expense_list")

    else:
        form = EmployeeExpenseForm()

    return _page(
        request,
        "employee_expense_form.html",
        {"form": form},
    )


@login_required
@require_POST
def employee_expense_action(request, expense_id):

    role = _role(request.user)

    expense = get_object_or_404(
        EmployeeExpense,
        pk=expense_id,
    )

    action = request.POST.get("action", "").strip()

    # SUPERVISOR REVIEW
    if role == "supervisor":

        if expense.status != "pending_review":
            messages.error(
                request,
                "This expense is not waiting for supervisor review.",
            )

        elif action == "review":

            expense.status = "supervisor_reviewed"
            expense.reviewed_by = request.user
            expense.reviewed_at = timezone.now()
            expense.review_notes = request.POST.get(
                "reason", ""
            ).strip()

            expense.save(
                update_fields=[
                    "status",
                    "reviewed_by",
                    "reviewed_at",
                    "review_notes",
                ]
            )

            messages.success(
                request,
                "Expense reviewed and sent to the administrator.",
            )

        elif action == "supervisor_reject":

            reason = request.POST.get(
                "reason", ""
            ).strip()

            if not reason:
                messages.error(
                    request,
                    "Enter a reason for rejecting this expense.",
                )

            else:
                expense.status = "supervisor_rejected"
                expense.reviewed_by = request.user
                expense.reviewed_at = timezone.now()
                expense.review_notes = reason

                expense.save(
                    update_fields=[
                        "status",
                        "reviewed_by",
                        "reviewed_at",
                        "review_notes",
                    ]
                )

                messages.success(
                    request,
                    "Expense rejected at supervisor review.",
                )

        else:
            return _forbidden()

    # ADMINISTRATOR APPROVAL AND PAYMENT
    elif role == "admin":

        if (
            expense.status == "supervisor_reviewed"
            and action in ("approve", "reject")
        ):

            if action == "approve":

                expense.status = "approved"
                expense.approved_by = request.user
                expense.approved_at = timezone.now()
                expense.rejection_reason = ""

                expense.save(
                    update_fields=[
                        "status",
                        "approved_by",
                        "approved_at",
                        "rejection_reason",
                    ]
                )

                messages.success(
                    request,
                    "Employee expense approved.",
                )

            else:

                reason = request.POST.get(
                    "reason", ""
                ).strip()

                if not reason:
                    messages.error(
                        request,
                        "Enter a reason for rejecting this expense.",
                    )

                else:
                    expense.status = "admin_rejected"
                    expense.approved_by = request.user
                    expense.approved_at = timezone.now()
                    expense.rejection_reason = reason

                    expense.save(
                        update_fields=[
                            "status",
                            "approved_by",
                            "approved_at",
                            "rejection_reason",
                        ]
                    )

                    messages.success(
                        request,
                        "Employee expense rejected by administrator.",
                    )

        elif (
            expense.status == "approved"
            and action == "paid"
        ):

            expense.status = "paid"
            expense.paid_by = request.user
            expense.paid_at = timezone.localdate()

            expense.save(
                update_fields=[
                    "status",
                    "paid_by",
                    "paid_at",
                ]
            )

            messages.success(
                request,
                "Employee expense payment recorded.",
            )

        else:
            messages.error(
                request,
                "That action is not valid for the current expense status.",
            )

    else:
        return _forbidden()

    return redirect("employee_expense_list")


@login_required
def supervisor_daily_report(request):

    role = _role(request.user)

    if role not in ("admin", "supervisor"):
        return _forbidden()

    selected_date_text = request.GET.get(
        "date", ""
    ).strip()

    selected_date = (
        parse_date(selected_date_text)
        if selected_date_text
        else timezone.localdate()
    )

    if selected_date is None:
        messages.error(
            request,
            "Enter a valid report date.",
        )
        selected_date = timezone.localdate()

    bookings = Booking.objects.filter(
        date=selected_date
    ).prefetch_related(
        "assigned_employees__user"
    ).order_by(
        "time",
        "customer_name",
    )

    completed = bookings.filter(
        status__iexact="completed"
    )

    job_expenses = Expense.objects.filter(
        date=selected_date
    ).select_related("booking")

    employee_expenses = EmployeeExpense.objects.filter(
        expense_date=selected_date
    ).select_related(
        "employee__user",
        "recorded_by",
        "reviewed_by",
    )

    rentals = DailyCarRental.objects.filter(
        start_date__lte=selected_date,
        end_date__gte=selected_date,
    ).select_related("booking")

    # Attendance for the selected date
    from .models import AttendanceRecord, SupervisorDailyReport
    attendance = AttendanceRecord.objects.filter(
        date=selected_date
    ).select_related("employee__user").order_by("employee__user__username")

    # Submitted daily report for the selected date (any supervisor)
    daily_reports = SupervisorDailyReport.objects.filter(
        report_date=selected_date
    ).select_related("supervisor")

    job_expense_total = (
        job_expenses.aggregate(
            total=Sum("total")
        )["total"] or 0
    )

    employee_expense_total = (
        employee_expenses.exclude(
            status__in=[
                "supervisor_rejected",
                "admin_rejected",
            ]
        ).aggregate(
            total=Sum("amount")
        )["total"] or 0
    )

    return _page(
        request,
        "supervisor_daily_report.html",
        {
            "report_date": selected_date,
            "bookings": bookings,
            "completed_bookings": completed,
            "job_expenses": job_expenses,
            "employee_expenses": employee_expenses,
            "rentals": rentals,
            "attendance": attendance,
            "daily_reports": daily_reports,
            "job_expense_total": job_expense_total,
            "employee_expense_total": employee_expense_total,
            "pending_review_count": employee_expenses.filter(
                status="pending_review"
            ).count(),
        },
    )
