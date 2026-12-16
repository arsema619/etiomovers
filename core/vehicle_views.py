"""
Vehicle History views — fuel logs, repair/oil-change logs, odometer tracking.
Admin / Supervisor can manage; employees can view.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .models import CompanyVehicle, VehicleFuelLog, VehicleRepairLog, Profile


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


# ─── VEHICLE LIST ─────────────────────────────────────────────────────────────

@login_required
def vehicle_list(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor", "employee"):
        return _forbidden()

    vehicles = CompanyVehicle.objects.all()
    query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    if query:
        vehicles = vehicles.filter(
            Q(plate_number__icontains=query)
            | Q(make__icontains=query)
            | Q(model__icontains=query)
        )
    if status_filter in ("active", "maintenance", "retired"):
        vehicles = vehicles.filter(status=status_filter)

    return render(request, "vehicle_list.html", {
        "vehicles": vehicles,
        "role": role,
        "search": query,
        "selected_status": status_filter,
        "can_manage": role in ("admin", "supervisor"),
    })


# ─── VEHICLE CREATE / EDIT ────────────────────────────────────────────────────

@login_required
def vehicle_create(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    if request.method == "POST":
        plate = request.POST.get("plate_number", "").strip().upper()
        make = request.POST.get("make", "").strip()
        model_name = request.POST.get("model", "").strip()
        year = request.POST.get("year", "").strip()
        vehicle_type = request.POST.get("vehicle_type", "").strip()
        current_km = request.POST.get("current_km", "0").strip()
        status_val = request.POST.get("status", "active").strip()
        notes = request.POST.get("notes", "").strip()

        errors = []
        if not plate:
            errors.append("Plate number is required.")
        if not make:
            errors.append("Make is required.")
        if CompanyVehicle.objects.filter(plate_number=plate).exists():
            errors.append(f"A vehicle with plate {plate} already exists.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, "vehicle_form.html", {
                "role": role, "post": request.POST,
            })

        CompanyVehicle.objects.create(
            plate_number=plate,
            make=make,
            model=model_name,
            year=int(year) if year.isdigit() else None,
            vehicle_type=vehicle_type,
            current_km=float(current_km) if current_km else 0,
            status=status_val,
            notes=notes,
        )
        messages.success(request, "Vehicle added.")
        return redirect("vehicle_list")

    return render(request, "vehicle_form.html", {"role": role})


@login_required
def vehicle_edit(request, vehicle_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    vehicle = get_object_or_404(CompanyVehicle, pk=vehicle_id)

    if request.method == "POST":
        vehicle.plate_number = request.POST.get("plate_number", vehicle.plate_number).strip().upper()
        vehicle.make = request.POST.get("make", vehicle.make).strip()
        vehicle.model = request.POST.get("model", vehicle.model).strip()
        year = request.POST.get("year", "").strip()
        vehicle.year = int(year) if year.isdigit() else None
        vehicle.vehicle_type = request.POST.get("vehicle_type", "").strip()
        current_km = request.POST.get("current_km", "0").strip()
        vehicle.current_km = float(current_km) if current_km else vehicle.current_km
        vehicle.status = request.POST.get("status", vehicle.status)
        vehicle.notes = request.POST.get("notes", "").strip()
        vehicle.save()
        messages.success(request, "Vehicle updated.")
        return redirect("vehicle_list")

    return render(request, "vehicle_form.html", {
        "role": role, "vehicle": vehicle,
    })


# ─── VEHICLE DETAIL (history) ─────────────────────────────────────────────────

@login_required
def vehicle_detail(request, vehicle_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor", "employee"):
        return _forbidden()

    vehicle = get_object_or_404(CompanyVehicle, pk=vehicle_id)
    fuel_logs = vehicle.fuel_logs.select_related("recorded_by").order_by("-date", "-id")
    repair_logs = vehicle.repair_logs.select_related("recorded_by").order_by("-date", "-id")

    total_fuel_cost = fuel_logs.aggregate(v=Sum("total_cost"))["v"] or 0
    total_repair_cost = repair_logs.aggregate(v=Sum("cost"))["v"] or 0

    # Upcoming services (next_service_date set and >= today)
    from datetime import date as _date
    upcoming = repair_logs.filter(next_service_date__gte=_date.today()).order_by("next_service_date")

    return render(request, "vehicle_detail.html", {
        "vehicle": vehicle,
        "fuel_logs": fuel_logs,
        "repair_logs": repair_logs,
        "total_fuel_cost": total_fuel_cost,
        "total_repair_cost": total_repair_cost,
        "upcoming_service": upcoming,
        "role": role,
        "can_manage": role in ("admin", "supervisor"),
    })


# ─── FUEL LOG ─────────────────────────────────────────────────────────────────

@login_required
def fuel_log_create(request, vehicle_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    vehicle = get_object_or_404(CompanyVehicle, pk=vehicle_id)

    if request.method == "POST":
        log_date = request.POST.get("date", "").strip()
        odometer_km = request.POST.get("odometer_km", "").strip()
        litres = request.POST.get("litres", "").strip()
        cost_per_litre = request.POST.get("cost_per_litre", "").strip()
        fuel_station = request.POST.get("fuel_station", "").strip()
        notes = request.POST.get("notes", "").strip()

        errors = []
        if not log_date:
            errors.append("Date is required.")
        try:
            odo = float(odometer_km)
            ltr = float(litres)
            cpl = float(cost_per_litre)
            total_cost = round(ltr * cpl, 2)
            if ltr <= 0 or cpl <= 0:
                raise ValueError
        except (ValueError, TypeError):
            errors.append("Enter valid positive numbers for odometer, litres and cost.")
            odo = ltr = cpl = total_cost = 0

        if errors:
            for e in errors:
                messages.error(request, e)
            return redirect("vehicle_detail", vehicle_id=vehicle_id)

        VehicleFuelLog.objects.create(
            vehicle=vehicle,
            date=log_date,
            odometer_km=odo,
            litres=ltr,
            cost_per_litre=cpl,
            total_cost=total_cost,
            fuel_station=fuel_station,
            notes=notes,
            recorded_by=request.user,
        )
        # Update vehicle current km if this is higher
        if odo > float(vehicle.current_km):
            vehicle.current_km = odo
            vehicle.save(update_fields=["current_km", "updated_at"])

        messages.success(request, f"Fuel log recorded — {total_cost:.2f} ETB.")
        return redirect("vehicle_detail", vehicle_id=vehicle_id)

    return redirect("vehicle_detail", vehicle_id=vehicle_id)


# ─── REPAIR LOG ───────────────────────────────────────────────────────────────

@login_required
def repair_log_create(request, vehicle_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    vehicle = get_object_or_404(CompanyVehicle, pk=vehicle_id)

    if request.method == "POST":
        log_date = request.POST.get("date", "").strip()
        repair_type = request.POST.get("repair_type", "other").strip()
        description = request.POST.get("description", "").strip()
        odometer_km = request.POST.get("odometer_km", "").strip()
        cost = request.POST.get("cost", "").strip()
        garage_name = request.POST.get("garage_name", "").strip()
        next_service_km = request.POST.get("next_service_km", "").strip()
        next_service_date = request.POST.get("next_service_date", "").strip()
        receipt_file = request.FILES.get("receipt")
        notes = request.POST.get("notes", "").strip()

        errors = []
        if not log_date:
            errors.append("Date is required.")
        if not description:
            errors.append("Description is required.")
        try:
            cost_val = float(cost)
            if cost_val < 0:
                raise ValueError
        except (ValueError, TypeError):
            errors.append("Enter a valid cost.")
            cost_val = 0

        odo_val = None
        if odometer_km:
            try:
                odo_val = float(odometer_km)
            except ValueError:
                errors.append("Enter a valid odometer reading.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return redirect("vehicle_detail", vehicle_id=vehicle_id)

        VehicleRepairLog.objects.create(
            vehicle=vehicle,
            date=log_date,
            repair_type=repair_type,
            description=description,
            odometer_km=odo_val,
            cost=cost_val,
            garage_name=garage_name,
            next_service_km=float(next_service_km) if next_service_km else None,
            next_service_date=next_service_date if next_service_date else None,
            receipt=receipt_file,
            notes=notes,
            recorded_by=request.user,
        )
        if odo_val and odo_val > float(vehicle.current_km):
            vehicle.current_km = odo_val
            vehicle.save(update_fields=["current_km", "updated_at"])

        messages.success(request, "Repair / maintenance log recorded.")
        return redirect("vehicle_detail", vehicle_id=vehicle_id)

    return redirect("vehicle_detail", vehicle_id=vehicle_id)


# ─── FULL VEHICLE HISTORY LIST ────────────────────────────────────────────────

@login_required
def vehicle_history(request):
    """Combined view of all vehicles with cost summaries."""
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    vehicles = CompanyVehicle.objects.prefetch_related("fuel_logs", "repair_logs")

    data = []
    for v in vehicles:
        fuel_total = v.fuel_logs.aggregate(t=Sum("total_cost"))["t"] or 0
        repair_total = v.repair_logs.aggregate(t=Sum("cost"))["t"] or 0
        last_oil = v.repair_logs.filter(repair_type="oil_change").order_by("-date").first()
        data.append({
            "vehicle": v,
            "fuel_total": fuel_total,
            "repair_total": repair_total,
            "total_cost": fuel_total + repair_total,
            "last_oil_change": last_oil,
        })

    return render(request, "vehicle_history.html", {
        "vehicle_data": data,
        "role": role,
    })
