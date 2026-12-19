
from django.contrib import admin, messages
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone


from .models import (
    Profile,
    Booking,
    Expense,
    MonthlyExpense,
    BusinessRule,
    StoreItem,
    StockMovement,
    EmployeeRecord,
    EmployeeAllowance,
    OfficeReceipt,
    DailyCarRental,
    EmployeeExpense,
    CompanyVehicle,
    VehicleFuelLog,
    VehicleRepairLog,
    AttendanceRecord,
    SupervisorDailyReport,
    CompanyDocument,
)


# --------------------------------------------------
# ROLE PERMISSION HELPERS
# --------------------------------------------------

def user_has_role(user, *roles):
    if not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    role = Profile.objects.filter(
        user_id=user.pk
    ).values_list("role", flat=True).first()

    return role in roles


class RoleRestrictedAdminMixin:
    allowed_roles = ()

    def has_module_permission(self, request):
        return user_has_role(request.user, *self.allowed_roles)

    def has_view_permission(self, request, obj=None):
        return user_has_role(request.user, *self.allowed_roles)

    def has_add_permission(self, request):
        return user_has_role(request.user, *self.allowed_roles)

    def has_change_permission(self, request, obj=None):
        return user_has_role(request.user, *self.allowed_roles)


# --------------------------------------------------
# EXISTING MODELS
# --------------------------------------------------

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    list_filter = ('role',)
    search_fields = ('user__username',)

    fields = ('user', 'role')
    
admin.site.register(Booking)
admin.site.register(Expense)
admin.site.register(MonthlyExpense)
admin.site.register(BusinessRule)


# --------------------------------------------------
# STORE MANAGEMENT
# --------------------------------------------------

@admin.register(StoreItem)
class StoreItemAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "store_type",
        "category",
        "quantity",
        "unit",
        "low_stock_threshold",
        "is_active",
    )

    list_filter = ("store_type", "category", "is_active")
    search_fields = ("name", "category")
    list_editable = ("is_active",)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "item",
        "movement_type",
        "quantity",
        "date",
        "recorded_by",
        "reason",
    )

    list_filter = ("movement_type", "date")
    search_fields = ("item__name", "reason")
    readonly_fields = ("date",)

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# EMPLOYEE MANAGEMENT
# --------------------------------------------------

@admin.register(EmployeeRecord)
class EmployeeRecordAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "user",
        "employment_type",
        "start_date",
        "end_date",
        "is_active",
    )

    list_filter = ("employment_type", "is_active")
    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
    )

    readonly_fields = ("created_at", "updated_at")

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# EMPLOYEE ALLOWANCES
# --------------------------------------------------

@admin.register(EmployeeAllowance)
class EmployeeAllowanceAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "employee",
        "amount",
        "allowance_date",
        "description",
        "status",
        "recorded_by",
    )

    list_filter = ("status", "allowance_date")
    search_fields = (
        "employee__user__username",
        "description",
    )

    readonly_fields = ("created_at",)

    actions = ("mark_allowances_paid",)

   
    


    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))

        # Supervisors can record allowances but cannot mark them paid.
        if not user_has_role(request.user, "admin"):
            fields.extend(("status", "paid_at"))

        return fields

    @admin.action(description="Mark selected allowances as paid (Admin only)")
    def mark_allowances_paid(self, request, queryset):
        if not user_has_role(request.user, "admin"):
            self.message_user(
                request,
                "Only an administrator can mark allowances as paid.",
                level=messages.ERROR,
            )
            return

        count = 0

        for allowance in queryset.filter(status="pending"):
            allowance.status = "paid"
            allowance.paid_at = timezone.localdate()
            allowance.save(update_fields=["status", "paid_at"])
            count += 1

        self.message_user(
            request,
            f"{count} allowance record(s) marked as paid.",
            level=messages.SUCCESS,
        )

    def has_delete_permission(self, request, obj=None):
        return False



# --------------------------------------------------
# OFFICE RECEIPT MANAGEMENT
# --------------------------------------------------

class OfficeReceiptAdminForm(forms.ModelForm):
    class Meta:
        model = OfficeReceipt
        fields = "__all__"

    def clean_attachment(self):
        attachment = self.cleaned_data.get("attachment")

        if not self.instance.pk and not attachment:
            raise ValidationError(
                "A scanned image or document must be attached to every receipt."
            )

        return attachment


@admin.register(OfficeReceipt)
class OfficeReceiptAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin",)

    form = OfficeReceiptAdminForm

    list_display = (
        "receipt_number",
        "transaction_date",
        "transaction_type",
        "party_name",
        "amount",
        "payment_method",
        "status",
        "recorded_by",
        "approved_by",
    )

    list_filter = (
        "transaction_type",
        "payment_method",
        "status",
        "transaction_date",
        "department",
    )

    search_fields = (
        "receipt_number",
        "party_name",
        "purpose",
        "booking__customer_name",
    )

    date_hierarchy = "transaction_date"

    readonly_fields = (
        "status",
        "approved_by",
        "approved_at",
        "recorded_by",
        "created_at",
    )

    actions = ("approve_selected_receipts",)

    def get_readonly_fields(self, request, obj=None):
        # Keep issued receipt details unchanged.
        # Corrections will be recorded separately in a future module.
        if obj:
            return tuple(
                field.name for field in self.model._meta.fields
            )

        return super().get_readonly_fields(request, obj)

    def save_model(self, request, obj, form, change):
        if not change and not obj.recorded_by:
            obj.recorded_by = request.user

        super().save_model(request, obj, form, change)

    @admin.action(description="Approve selected pending receipts")
    def approve_selected_receipts(self, request, queryset):
        if not user_has_role(request.user, "admin"):
            self.message_user(
                request,
                "Only an administrator can approve receipts.",
                level=messages.ERROR,
            )
            return

        count = 0

        for receipt in queryset.filter(status="pending"):
            receipt.status = "approved"
            receipt.approved_by = request.user
            receipt.approved_at = timezone.now()

            receipt.save(
                update_fields=[
                    "status",
                    "approved_by",
                    "approved_at",
                ]
            )

            count += 1

        self.message_user(
            request,
            f"{count} receipt(s) approved.",
            level=messages.SUCCESS,
        )

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# DAILY CAR RENTAL MANAGEMENT
# --------------------------------------------------

@admin.register(DailyCarRental)
class DailyCarRentalAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin",)

    list_display = (
        "booking",
        "provider_name",
        "vehicle_type",
        "vehicle_plate",
        "start_date",
        "end_date",
        "total_rental_cost",
        "amount_paid",
        "balance_due",
        "status",
    )

    list_filter = (
        "status",
        "vehicle_type",
        "start_date",
    )

    search_fields = (
        "provider_name",
        "vehicle_plate",
        "booking__customer_name",
    )

    readonly_fields = (
        "total_paid",
        "balance_due",
        "created_at",
    )

    # The client selected rental fee only as the rental cost category.
    # Deposits remain zero by default; payment is recorded after rental.
    fields = (
        "booking",
        "provider_name",
        "provider_phone",
        "vehicle_type",
        "vehicle_plate",
        "start_date",
        "end_date",
        "daily_rate",
        "total_rental_cost",
        "amount_paid",
        "status",
        "recorded_by",
        "notes",
        "total_paid",
        "balance_due",
        "created_at",
    )

    def save_model(self, request, obj, form, change):
        if not change and not obj.recorded_by:
            obj.recorded_by = request.user

        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False

    
@admin.register(EmployeeExpense)
class EmployeeExpenseAdmin(admin.ModelAdmin):

    list_display = (
        "employee",
        "expense_date",
        "category",
        "amount",
        "status",
        "recorded_by",
        "reviewed_by",
        "approved_by",
        "paid_by",
    )

    list_filter = (
        "status",
        "category",
        "expense_date",
    )

    search_fields = (
        "employee__user__username",
        "employee__user__first_name",
        "employee__user__last_name",
        "description",
    )

    readonly_fields = (
        "recorded_by",
        "reviewed_by",
        "reviewed_at",
        "approved_by",
        "approved_at",
        "paid_by",
        "paid_at",
        "created_at",
    )

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# VEHICLE FLEET MANAGEMENT
# --------------------------------------------------

@admin.register(CompanyVehicle)
class CompanyVehicleAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "plate_number",
        "make",
        "model",
        "year",
        "vehicle_type",
        "current_km",
        "status",
    )
    list_filter = ("status", "vehicle_type")
    search_fields = ("plate_number", "make", "model")
    readonly_fields = ("created_at", "updated_at")


@admin.register(VehicleFuelLog)
class VehicleFuelLogAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "vehicle",
        "date",
        "odometer_km",
        "litres",
        "cost_per_litre",
        "total_cost",
        "fuel_station",
        "recorded_by",
    )
    list_filter = ("date", "fuel_station")
    search_fields = ("vehicle__plate_number", "fuel_station", "notes")
    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        if not change and not obj.recorded_by:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(VehicleRepairLog)
class VehicleRepairLogAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "vehicle",
        "date",
        "repair_type",
        "cost",
        "garage_name",
        "next_service_date",
        "recorded_by",
    )
    list_filter = ("repair_type", "date")
    search_fields = ("vehicle__plate_number", "description", "garage_name")
    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        if not change and not obj.recorded_by:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# ATTENDANCE
# --------------------------------------------------

@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = ("employee", "date", "check_in", "check_out", "recorded_by")
    list_filter = ("date",)
    search_fields = ("employee__user__username", "notes")
    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        if not change and not obj.recorded_by:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# SUPERVISOR DAILY REPORT
# --------------------------------------------------

@admin.register(SupervisorDailyReport)
class SupervisorDailyReportAdmin(RoleRestrictedAdminMixin, admin.ModelAdmin):
    allowed_roles = ("admin", "supervisor")

    list_display = (
        "supervisor",
        "report_date",
        "jobs_completed",
        "jobs_pending",
        "jobs_delayed",
    )
    list_filter = ("report_date",)
    search_fields = ("supervisor__username", "notes", "problems_complaints")
    readonly_fields = ("submitted_at",)

    def has_delete_permission(self, request, obj=None):
        return False


# --------------------------------------------------
# COMPANY DOCUMENT SETTINGS (signature + stamp)
# --------------------------------------------------

@admin.register(CompanyDocument)
class CompanyDocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "signature_image", "stamp_image", "updated_at")
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not CompanyDocument.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


