"""
Office Receipt (Dereseg) views.
Admin creates/approves; supervisor can view.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .models import OfficeReceipt, Profile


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


# ─── LIST ────────────────────────────────────────────────────────────────────

@login_required
def receipt_list(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    receipts = OfficeReceipt.objects.select_related(
        "recorded_by", "approved_by"
    )

    # Filters
    status = request.GET.get("status", "").strip()
    tx_type = request.GET.get("type", "").strip()
    query = request.GET.get("q", "").strip()
    date_from = parse_date(request.GET.get("from", ""))
    date_to = parse_date(request.GET.get("to", ""))

    if status in ("pending", "approved", "rejected"):
        receipts = receipts.filter(status=status)
    if tx_type in ("money_in", "money_out"):
        receipts = receipts.filter(transaction_type=tx_type)
    if query:
        receipts = receipts.filter(
            Q(receipt_number__icontains=query)
            | Q(party_name__icontains=query)
            | Q(purpose__icontains=query)
        )
    if date_from:
        receipts = receipts.filter(transaction_date__gte=date_from)
    if date_to:
        receipts = receipts.filter(transaction_date__lte=date_to)

    total_in = receipts.filter(transaction_type="money_in", status="approved").aggregate(
        v=Sum("amount")
    )["v"] or 0
    total_out = receipts.filter(transaction_type="money_out", status="approved").aggregate(
        v=Sum("amount")
    )["v"] or 0

    return render(request, "receipt_list.html", {
        "receipts": receipts.order_by("-transaction_date", "-id"),
        "role": role,
        "selected_status": status,
        "selected_type": tx_type,
        "search": query,
        "total_in": total_in,
        "total_out": total_out,
        "net": total_in - total_out,
    })


# ─── CREATE ───────────────────────────────────────────────────────────────────

@login_required
def receipt_create(request):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()

    if request.method == "POST":
        receipt_number = request.POST.get("receipt_number", "").strip()
        transaction_date = request.POST.get("transaction_date", "").strip()
        transaction_type = request.POST.get("transaction_type", "").strip()
        party_name = request.POST.get("party_name", "").strip()
        amount = request.POST.get("amount", "").strip()
        payment_method = request.POST.get("payment_method", "cash").strip()
        purpose = request.POST.get("purpose", "").strip()
        department = request.POST.get("department", "Office").strip()
        notes = request.POST.get("notes", "").strip()
        booking_id = request.POST.get("booking", "").strip()
        attachment = request.FILES.get("attachment")

        errors = []
        if not receipt_number:
            errors.append("Receipt number is required.")
        if not transaction_date:
            errors.append("Date is required.")
        if not party_name:
            errors.append("Payer / recipient name is required.")
        if not purpose:
            errors.append("Purpose is required.")
        try:
            amount_val = float(amount)
            if amount_val <= 0:
                errors.append("Amount must be greater than zero.")
        except (ValueError, TypeError):
            errors.append("Enter a valid amount.")
            amount_val = 0

        if OfficeReceipt.objects.filter(receipt_number=receipt_number).exists():
            errors.append("A receipt with this number already exists.")

        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, "receipt_form.html", {
                "role": role, "post": request.POST,
            })

        from .models import Booking
        booking = None
        if booking_id:
            try:
                booking = Booking.objects.get(pk=int(booking_id))
            except (Booking.DoesNotExist, ValueError):
                pass

        OfficeReceipt.objects.create(
            receipt_number=receipt_number,
            transaction_date=transaction_date,
            transaction_type=transaction_type,
            party_name=party_name,
            amount=amount_val,
            payment_method=payment_method,
            purpose=purpose,
            department=department,
            notes=notes,
            booking=booking,
            attachment=attachment,
            recorded_by=request.user,
            status="pending",
        )
        messages.success(request, "Receipt recorded and sent for approval.")
        return redirect("receipt_list")

    from .models import Booking as B
    return render(request, "receipt_form.html", {
        "role": role,
        "bookings": B.objects.order_by("-date")[:100],
    })


# ─── DETAIL ───────────────────────────────────────────────────────────────────

@login_required
def receipt_detail(request, receipt_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        return _forbidden()
    receipt = get_object_or_404(OfficeReceipt, pk=receipt_id)
    return render(request, "receipt_detail.html", {
        "receipt": receipt, "role": role,
    })


# ─── APPROVE / REJECT ─────────────────────────────────────────────────────────

@login_required
@require_POST
def receipt_action(request, receipt_id):
    if _role(request.user) != "admin":
        return _forbidden()

    receipt = get_object_or_404(OfficeReceipt, pk=receipt_id)
    action = request.POST.get("action", "").strip()

    if action == "approve" and receipt.status == "pending":
        receipt.status = "approved"
        receipt.approved_by = request.user
        receipt.approved_at = timezone.now()
        receipt.save(update_fields=["status", "approved_by", "approved_at"])
        messages.success(request, "Receipt approved.")

    elif action == "reject" and receipt.status == "pending":
        reason = request.POST.get("reason", "").strip()
        if not reason:
            messages.error(request, "Enter a reason before rejecting.")
        else:
            receipt.status = "rejected"
            receipt.notes = (receipt.notes + f"\n[Rejected: {reason}]").strip()
            receipt.save(update_fields=["status", "notes"])
            messages.success(request, "Receipt rejected.")

    else:
        messages.error(request, "That action is not valid for the current receipt status.")

    return redirect("receipt_list")
