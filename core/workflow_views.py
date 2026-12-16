from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .workflow_forms import EmployeeRecordForm, EmployeeAllowanceForm, BookingAssignmentForm
from .models import Booking, EmployeeAllowance, EmployeeRecord, Profile


def _user_role(user):
    if user.is_superuser:
        return "admin"
    return Profile.objects.filter(user=user).values_list("role", flat=True).first()


def _forbidden():
    return HttpResponseForbidden("You do not have permission to access this page.")


def _render(request, template, context=None):
    data = context or {}
    data["role"] = _user_role(request.user)
    return render(request, template, data)


@login_required
def employee_directory(request):
    role = _user_role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    employees = EmployeeRecord.objects.select_related("user").filter(
        user__profile__role="employee"
    )

    search = request.GET.get("q", "").strip()
    employment_type = request.GET.get("type", "").strip()
    status = request.GET.get("status", "").strip()

    if search:
        from django.db.models import Q
        employees = employees.filter(
            Q(user__username__icontains=search)
            | Q(user__first_name__icontains=search)
            | Q(user__last_name__icontains=search)
        )
    if employment_type in ("permanent", "temporary", "undecided"):
        employees = employees.filter(employment_type=employment_type)
    if status == "active":
        employees = employees.filter(is_active=True)
    elif status == "inactive":
        employees = employees.filter(is_active=False)

    return _render(request, "employee_directory.html", {
        "employees": employees.order_by("user__username"),
        "search": search,
        "selected_type": employment_type,
        "selected_status": status,
    })


@login_required
def employee_edit(request, employee_id):
    if _user_role(request.user) != "admin":
        return _forbidden()

    employee = get_object_or_404(
        EmployeeRecord.objects.select_related("user"),
        pk=employee_id,
        user__profile__role="employee",
    )

    if request.method == "POST":
        form = EmployeeRecordForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            messages.success(request, "Employee record updated.")
            return redirect("employee_directory")
    else:
        form = EmployeeRecordForm(instance=employee)

    return _render(request, "employee_edit.html", {
        "form": form,
        "employee": employee,
    })


@login_required
def allowance_list(request):
    role = _user_role(request.user)
    if role not in ("admin", "supervisor", "employee"):
        return _forbidden()

    allowances = EmployeeAllowance.objects.select_related(
        "employee__user", "recorded_by", "approved_by"
    )

    if role == "employee":
        allowances = allowances.filter(employee__user=request.user)

    status = request.GET.get("status", "").strip()
    if status in ("pending", "approved", "paid", "rejected", "cancelled"):
        allowances = allowances.filter(status=status)

    return _render(request, "allowance_list.html", {
        "allowances": allowances.order_by("-allowance_date", "-id"),
        "selected_status": status,
        "can_create": role in ("admin", "supervisor"),
        "can_review": role == "admin",
    })


@login_required
def allowance_create(request):
    if _user_role(request.user) not in ("admin", "supervisor"):
        return _forbidden()

    completed_jobs_count = None
    employee_id = request.GET.get("employee") or request.POST.get("employee")
    if employee_id:
        try:
            emp = EmployeeRecord.objects.get(pk=int(employee_id))
            completed_jobs_count = Booking.objects.filter(
                assigned_employees=emp,
                status__iexact="Completed"
            ).distinct().count()
        except (EmployeeRecord.DoesNotExist, ValueError):
            pass

    if request.method == "POST":
        form = EmployeeAllowanceForm(request.POST)
        if form.is_valid():
            allowance = form.save(commit=False)
            allowance.recorded_by = request.user
            allowance.status = "pending"
            allowance.save()
            messages.success(request, "Allowance recorded and sent for administrator approval.")
            return redirect("allowance_list")
    else:
        form = EmployeeAllowanceForm()

    return _render(request, "allowance_form.html", {
        "form": form,
        "completed_jobs_count": completed_jobs_count,
    })


@login_required
@require_POST
def allowance_action(request, allowance_id):
    if _user_role(request.user) != "admin":
        return _forbidden()

    allowance = get_object_or_404(EmployeeAllowance, pk=allowance_id)
    action = request.POST.get("action", "").strip()

    if action == "approve" and allowance.status == "pending":
        allowance.status = "approved"
        allowance.approved_by = request.user
        allowance.approved_at = timezone.now()
        allowance.rejection_reason = ""
        allowance.save(update_fields=["status", "approved_by", "approved_at", "rejection_reason"])
        messages.success(request, "Allowance approved.")

    elif action == "reject" and allowance.status == "pending":
        reason = request.POST.get("reason", "").strip()
        if not reason:
            messages.error(request, "Enter a reason before rejecting an allowance.")
        else:
            allowance.status = "rejected"
            allowance.approved_by = request.user
            allowance.approved_at = timezone.now()
            allowance.rejection_reason = reason
            allowance.save(update_fields=["status", "approved_by", "approved_at", "rejection_reason"])
            messages.success(request, "Allowance rejected and the reason recorded.")

    elif action == "paid" and allowance.status == "approved":
        allowance.status = "paid"
        allowance.paid_at = timezone.localdate()
        allowance.save(update_fields=["status", "paid_at"])
        messages.success(request, "Allowance marked as paid.")

    else:
        messages.error(request, "That action is not valid for the current allowance status.")

    return redirect("allowance_list")


@login_required
def assign_booking_employees(request, booking_id):
    if _user_role(request.user) not in ("admin", "supervisor"):
        return _forbidden()

    booking = get_object_or_404(Booking, pk=booking_id)

    if request.method == "POST":
        form = BookingAssignmentForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, "Employees assigned to the moving job.")
            return redirect("upcoming_bookings")
    else:
        form = BookingAssignmentForm(instance=booking)

    return _render(request, "booking_assign_employees.html", {
        "form": form,
        "booking": booking,
    })


@login_required
def my_jobs(request):
    if _user_role(request.user) != "employee":
        return _forbidden()

    from datetime import date as _date
    today = _date.today()

    jobs = Booking.objects.filter(
        assigned_employees__user=request.user
    ).distinct().order_by("date", "time")

    return _render(request, "my_jobs.html", {"jobs": jobs, "today": today})


# ─── SUPERVISOR DAILY REPORT SUBMISSION ──────────────────────────────────────

from .models import SupervisorDailyReport


@login_required
def supervisor_report_submit(request):
    if _user_role(request.user) != "supervisor":
        return _forbidden()

    from datetime import date as _date
    from .models import AttendanceRecord, Booking, Expense
    from django.db.models import Sum as _Sum

    today = _date.today()
    existing = SupervisorDailyReport.objects.filter(
        supervisor=request.user, report_date=today
    ).first()

    if request.method == "POST":
        data = request.POST
        jobs_completed = int(data.get("jobs_completed") or 0)
        jobs_pending = int(data.get("jobs_pending") or 0)
        jobs_delayed = int(data.get("jobs_delayed") or 0)
        employees_present = data.get("employees_present", "")
        employees_attended_count = int(data.get("employees_attended_count") or 0)
        daily_expense_total = float(data.get("daily_expense_total") or 0)
        vehicles_used = data.get("vehicles_used", "")
        materials_used = data.get("materials_used", "")
        problems_complaints = data.get("problems_complaints", "")
        notes = data.get("notes", "")

        if existing:
            existing.jobs_completed = jobs_completed
            existing.jobs_pending = jobs_pending
            existing.jobs_delayed = jobs_delayed
            existing.employees_present = employees_present
            existing.employees_attended_count = employees_attended_count
            existing.daily_expense_total = daily_expense_total
            existing.vehicles_used = vehicles_used
            existing.materials_used = materials_used
            existing.problems_complaints = problems_complaints
            existing.notes = notes
            existing.save()
            messages.success(request, "Daily report updated.")
        else:
            SupervisorDailyReport.objects.create(
                supervisor=request.user,
                report_date=today,
                jobs_completed=jobs_completed,
                jobs_pending=jobs_pending,
                jobs_delayed=jobs_delayed,
                employees_present=employees_present,
                employees_attended_count=employees_attended_count,
                daily_expense_total=daily_expense_total,
                vehicles_used=vehicles_used,
                materials_used=materials_used,
                problems_complaints=problems_complaints,
                notes=notes,
            )
            messages.success(request, "Daily report submitted successfully.")
        return redirect("supervisor_dashboard")

    # Reference data shown below the form
    today_bookings = Booking.objects.filter(date=today).order_by("time")
    today_expenses = Expense.objects.filter(date=today).select_related("booking")
    expense_total = today_expenses.aggregate(v=_Sum("total"))["v"] or 0
    attendance_today = AttendanceRecord.objects.filter(
        date=today
    ).select_related("employee__user").order_by("employee__user__username")

    return _render(request, "supervisor_report_form.html", {
        "today": today,
        "existing": existing,
        "today_bookings": today_bookings,
        "today_expenses": today_expenses,
        "expense_total": expense_total,
        "attendance_today": attendance_today,
    })


@login_required
def supervisor_report_list(request):
    role = _user_role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    reports = SupervisorDailyReport.objects.select_related("supervisor").order_by("-report_date")
    return _render(request, "supervisor_report_list.html", {"reports": reports, "role": role})
