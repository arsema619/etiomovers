"""Attendance check-in / check-out views."""
from datetime import date as _date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import AttendanceRecord, EmployeeRecord, Profile


def _role(user):
    if user.is_superuser:
        return "admin"
    return Profile.objects.filter(user=user).values_list("role", flat=True).first() or ""


@login_required
def attendance_list(request):
    role = _role(request.user)
    today = _date.today()

    if role in ("admin", "supervisor"):
        records = AttendanceRecord.objects.select_related(
            "employee__user"
        ).order_by("-date", "employee__user__username")
        # filter by date
        filter_date = request.GET.get("date", "")
        if filter_date:
            records = records.filter(date=filter_date)
        else:
            records = records.filter(date=today)
        # today's attendance for self check-in widget
        my_record = None
    else:
        # employee: show own records
        try:
            emp = request.user.employee_record
        except Exception:
            messages.error(request, "No employee record found for your account.")
            return redirect("/employee-dashboard/")
        records = AttendanceRecord.objects.filter(
            employee=emp
        ).order_by("-date")[:30]
        try:
            my_record = AttendanceRecord.objects.get(employee=emp, date=today)
        except AttendanceRecord.DoesNotExist:
            my_record = None

    return render(request, "attendance_list.html", {
        "records": records,
        "role": role,
        "today": today,
        "my_record": my_record,
        "filter_date": request.GET.get("date", str(today)),
    })


@login_required
@require_POST
def attendance_checkin(request):
    try:
        emp = request.user.employee_record
    except Exception:
        messages.error(request, "No employee record found.")
        return redirect("/employee-dashboard/")

    today = _date.today()
    now_time = timezone.localtime().time()

    record, created = AttendanceRecord.objects.get_or_create(
        employee=emp,
        date=today,
        defaults={"check_in": now_time, "recorded_by": request.user}
    )
    if not created:
        if record.check_in:
            messages.warning(request, f"You already checked in at {record.check_in.strftime('%H:%M')}.")
        else:
            record.check_in = now_time
            record.save(update_fields=["check_in"])
            messages.success(request, f"Checked in at {now_time.strftime('%H:%M')}.")
    else:
        messages.success(request, f"Checked in at {now_time.strftime('%H:%M')}.")

    return redirect("attendance_list")


@login_required
@require_POST
def attendance_checkout(request):
    try:
        emp = request.user.employee_record
    except Exception:
        messages.error(request, "No employee record found.")
        return redirect("/employee-dashboard/")

    today = _date.today()
    now_time = timezone.localtime().time()

    try:
        record = AttendanceRecord.objects.get(employee=emp, date=today)
        if not record.check_in:
            messages.error(request, "You must check in before checking out.")
        else:
            record.check_out = now_time
            record.save(update_fields=["check_out"])
            messages.success(request, f"Checked out at {now_time.strftime('%H:%M')}.")
    except AttendanceRecord.DoesNotExist:
        messages.error(request, "No check-in record found for today.")

    return redirect("attendance_list")


@login_required
def attendance_manage(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return HttpResponseForbidden("Access denied.")

    employees = EmployeeRecord.objects.filter(
        is_active=True, user__profile__role="employee"
    ).select_related("user")

    if request.method == "POST":
        emp_id = request.POST.get("employee")
        att_date = request.POST.get("date")
        check_in = request.POST.get("check_in") or None
        check_out = request.POST.get("check_out") or None

        try:
            emp = EmployeeRecord.objects.get(pk=emp_id)
            record, _ = AttendanceRecord.objects.get_or_create(
                employee=emp, date=att_date,
                defaults={"recorded_by": request.user}
            )
            if check_in:
                record.check_in = check_in
            if check_out:
                record.check_out = check_out
            record.recorded_by = request.user
            record.save()
            messages.success(request, f"Attendance saved for {emp.user.username}.")
        except Exception as e:
            messages.error(request, f"Error: {e}")

        return redirect("attendance_manage")

    today = _date.today()
    today_records = AttendanceRecord.objects.filter(
        date=today
    ).select_related("employee__user")

    return render(request, "attendance_manage.html", {
        "employees": employees,
        "today_records": today_records,
        "role": role,
        "today": today,
    })
