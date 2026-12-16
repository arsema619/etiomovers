"""
Daily Car Rental views.
Admin / Supervisor can manage rentals; each rental is linked to a booking.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .models import Booking, DailyCarRental, Profile


def _role(user):
    if user.is_superuser:
        return "admin"
    return (
        Profile.objects.filter(user=user)
        .values_list("role", flat=True)
        .first()
        or ""
    )


def _forbidden():
    return HttpResponseForbidden("You do not have permission to access this page.")


# ─── LIST ─────────────────────────────────────────────────────────────────────

@login_required
def rental_list(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    rentals = DailyCarRental.objects.select_related(
        "booking", "recorded_by"
    )

    status = request.GET.get("status", "").strip()
    query = request.GET.get("q", "").strip()
    date_from = parse_date(request.GET.get("from", ""))
    date_to = parse_date(request.GET.get("to", ""))

    if status in ("reserved", "active", "returned", "cancelled"):
        rentals = rentals.filter(status=status)
    if query:
        rentals = rentals.filter(
            Q(provider_name__icontains=query)
            | Q(vehicle_plate__icontains=query)
            | Q(vehicle_type__icontains=query)
        )
    if date_from:
        rentals = rentals.filter(start_date__gte=date_from)
    if date_to:
        rentals = rentals.filter(start_date__lte=date_to)

    total_cost = rentals.aggregate(v=Sum("total_rental_cost"))["v"] or 0
    total_paid = rentals.aggregate(v=Sum("amount_paid"))["v"] or 0

    return render(request, "rental_list.html", {
        "rentals": rentals.order_by("-start_date", "-id"),
        "role": role,
        "selected_status": status,
        "search": query,
        "total_cost": total_cost,
        "total_paid": total_paid,
    })


# ─── CREATE ───────────────────────────────────────────────────────────────────

@login_required
def rental_create(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    if request.method == "POST":
        booking_id = request.POST.get("booking", "").strip()
        provider_name = request.POST.get("provider_name", "").strip()
        provider_phone = request.POST.get("provider_phone", "").strip()
        vehicle_type = request.POST.get("vehicle_type", "").strip()
        vehicle_plate = request.POST.get("vehicle_plate", "").strip()
        start_date = request.POST.get("start_date", "").strip()
        end_date = request.POST.get("end_date", "").strip()
        daily_rate = request.POST.get("daily_rate", "").strip()
        total_rental_cost = request.POST.get("total_rental_cost", "").strip()
        deposit_paid = request.POST.get("deposit_paid", "0").strip()
        amount_paid = request.POST.get("amount_paid", "0").strip()
        additional_charges = request.POST.get("additional_charges", "0").strip()
        status_val = request.POST.get("status", "reserved").strip()
        notes = request.POST.get("notes", "").strip()

        errors = []
        if not booking_id:
            errors.append("Select a booking.")
        if not provider_name:
            errors.append("Provider name is required.")
        if not vehicle_type:
            errors.append("Vehicle type is required.")
        if not start_date or not end_date:
            errors.append("Start and end dates are required.")

        try:
            daily_rate_val = float(daily_rate)
            total_cost_val = float(total_rental_cost)
            deposit_val = float(deposit_paid)
            amount_val = float(amount_paid)
            additional_val = float(additional_charges)
        except (ValueError, TypeError):
            errors.append("Enter valid numeric values for cost fields.")
            daily_rate_val = total_cost_val = deposit_val = amount_val = additional_val = 0

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, "rental_form.html", {
                "role": role,
                "bookings": Booking.objects.exclude(status="Completed").order_by("-date"),
                "post": request.POST,
            })

        try:
            booking = Booking.objects.get(pk=int(booking_id))
        except (Booking.DoesNotExist, ValueError):
            messages.error(request, "Booking not found.")
            return redirect("rental_list")

        DailyCarRental.objects.create(
            booking=booking,
            provider_name=provider_name,
            provider_phone=provider_phone,
            vehicle_type=vehicle_type,
            vehicle_plate=vehicle_plate,
            start_date=start_date,
            end_date=end_date,
            daily_rate=daily_rate_val,
            total_rental_cost=total_cost_val,
            deposit_paid=deposit_val,
            amount_paid=amount_val,
            additional_charges=additional_val,
            status=status_val,
            notes=notes,
            recorded_by=request.user,
        )
        messages.success(request, "Car rental recorded.")
        return redirect("rental_list")

    return render(request, "rental_form.html", {
        "role": role,
        "bookings": Booking.objects.exclude(status="Completed").order_by("-date"),
    })


# ─── EDIT ─────────────────────────────────────────────────────────────────────

@login_required
def rental_edit(request, rental_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    rental = get_object_or_404(DailyCarRental, pk=rental_id)

    if request.method == "POST":
        rental.provider_name = request.POST.get("provider_name", rental.provider_name).strip()
        rental.provider_phone = request.POST.get("provider_phone", "").strip()
        rental.vehicle_type = request.POST.get("vehicle_type", rental.vehicle_type).strip()
        rental.vehicle_plate = request.POST.get("vehicle_plate", "").strip()
        rental.start_date = request.POST.get("start_date", str(rental.start_date))
        rental.end_date = request.POST.get("end_date", str(rental.end_date))
        try:
            rental.daily_rate = float(request.POST.get("daily_rate") or rental.daily_rate)
            rental.total_rental_cost = float(request.POST.get("total_rental_cost") or rental.total_rental_cost)
            rental.deposit_paid = float(request.POST.get("deposit_paid") or 0)
            rental.amount_paid = float(request.POST.get("amount_paid") or 0)
            rental.additional_charges = float(request.POST.get("additional_charges") or 0)
        except (ValueError, TypeError):
            messages.error(request, "Enter valid numeric values.")
            return redirect("rental_list")
        rental.status = request.POST.get("status", rental.status)
        rental.notes = request.POST.get("notes", "").strip()
        rental.save()
        messages.success(request, "Rental updated.")
        return redirect("rental_list")

    return render(request, "rental_form.html", {
        "role": role,
        "rental": rental,
        "bookings": Booking.objects.order_by("-date")[:200],
    })


# ─── RECORD PAYMENT ───────────────────────────────────────────────────────────

@login_required
@require_POST
def rental_payment(request, rental_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    rental = get_object_or_404(DailyCarRental, pk=rental_id)
    from decimal import Decimal, InvalidOperation
    try:
        payment = Decimal(str(request.POST.get("payment_amount") or "0"))
        if payment <= 0:
            raise ValueError
    except (ValueError, TypeError, InvalidOperation):
        messages.error(request, "Enter a valid payment amount.")
        return redirect("rental_list")

    rental.amount_paid = (rental.amount_paid or Decimal("0")) + payment
    if rental.balance_due <= 0:
        rental.status = "returned"
    rental.save(update_fields=["amount_paid", "status"])
    messages.success(request, f"Payment of {payment:.2f} ETB recorded.")
    return redirect("rental_list")
