"""Document generation — Proforma Invoice, Letterhead."""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render

from .models import Booking, Profile, CompanyDocument


def _role(user):
    if user.is_superuser:
        return "admin"
    return Profile.objects.filter(user=user).values_list("role", flat=True).first() or ""


def _company():
    return CompanyDocument.get_solo()


@login_required
def proforma_invoice(request, booking_id):
    role = _role(request.user)
    if role not in ("admin", "supervisor"):
        dashboard = "/employee-dashboard/"
        return render(request, "403_with_logout.html", {
            "message": "Only admin and supervisor can view invoices.",
            "dashboard_url": dashboard,
        }, status=403)
    booking = get_object_or_404(Booking, pk=booking_id)
    return render(request, "proforma_invoice.html", {
        "booking": booking,
        "role": role,
        "company": _company(),
    })


@login_required
def letterhead_preview(request):
    role = _role(request.user)
    if role != "admin":
        return HttpResponseForbidden("Admin only.")
    return render(request, "letterhead.html", {
        "role": role,
        "company": _company(),
    })
