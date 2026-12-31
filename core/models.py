from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from datetime import date


class Booking(models.Model):

    TIME_CHOICES = [
        ('Morning', 'Morning'),
        ('Afternoon', 'Afternoon'),
        ('Evening', 'Evening'),
    ]

    OFFICE_CHOICES = [
        ('0973161615', '0973161615'),
        ('0973333778', '0973333778'),
        ('0912430457', '0912430457'),
    ]

    customer_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)

    office_phone = models.CharField(
        max_length=20,
        choices=OFFICE_CHOICES,
        default='0973161615'
    )

    from_location = models.CharField(max_length=100)
    to_location = models.CharField(max_length=100)

    time = models.CharField(
        max_length=20,
        choices=TIME_CHOICES,
        default='Morning'
    )

    total_price = models.FloatField()

    advance = models.FloatField(default=0)

    extra = models.FloatField(default=0)

    balance = models.FloatField(default=0)

    date = models.DateField()

    status = models.CharField(
        max_length=20,
        default='Pending'
    )

    completed_at = models.DateField(null=True, blank=True)

    def save(self, *args, **kwargs):
        # balance = total price + any extra charges (collected after the job)
        self.balance = (self.total_price or 0) + (self.extra or 0)

        if self.status == 'Completed' and not self.completed_at:
            self.completed_at = date.today()

        if self.status != 'Completed':
            self.completed_at = None

        super().save(*args, **kwargs)

    def __str__(self):
        return self.customer_name

    assigned_employees = models.ManyToManyField(
    "EmployeeRecord",
    blank=True,
    related_name="assigned_bookings",
)


class Expense(models.Model):

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE
    )

    labor = models.FloatField(default=0)
    packers = models.FloatField(default=0)
    supervisor = models.FloatField(default=0)
    driver = models.FloatField(default=0)
    stairs = models.FloatField(default=0)

    additional = models.FloatField(default=0)

    time = models.CharField(max_length=50, default='')

    derdare = models.IntegerField(default=0)
    night = models.IntegerField(default=0)
    long_way = models.IntegerField(default=0)
    carpenter = models.IntegerField(default=0)

    total = models.FloatField(default=0)

    date = models.DateField()

    def __str__(self):
        return f"Expense for Move {self.booking.id}"


class MonthlyExpense(models.Model):

    month = models.IntegerField()
    year = models.PositiveIntegerField(null=True, blank=True) 

    fuel = models.IntegerField(default=0)
    repair = models.IntegerField(default=0)
    oil = models.IntegerField(default=0)
    office_rent = models.IntegerField(default=0)
    house_rent = models.IntegerField(default=0)
    other = models.IntegerField(default=0)
    payment = models.FloatField(default=0)

    total = models.IntegerField(default=0)

    def __str__(self):
        return str(self.month)


class Profile(models.Model):

    ROLE_CHOICES = (
        ('admin', 'Admin'),
        ('supervisor', 'Supervisor'),
        ('employee', 'Employee'),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='employee'
    )

    def __str__(self):
        return self.user.username



@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


class BusinessRule(models.Model):

    content = models.TextField(blank=True, default='')

    def __str__(self):
        return "Business Rules"

    
class StoreItem(models.Model):

    STORE_CHOICES = [
        ('normal', 'Normal Store'),
        ('car', 'Car Store'),
    ]

    store_type = models.CharField(
        max_length=20,
        choices=STORE_CHOICES
    )

    name = models.CharField(max_length=150)
    category = models.CharField(max_length=100, blank=True)
    unit = models.CharField(max_length=30, default='piece')

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    low_stock_threshold = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=5
    )

    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_store_type_display()})"

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold


class StockMovement(models.Model):

    MOVEMENT_CHOICES = [
        ('IN', 'Stock Received'),
        ('OUT', 'Stock Issued'),
        ('ADJUSTMENT', 'Stock Adjustment'),
    ]

    item = models.ForeignKey(
        StoreItem,
        on_delete=models.PROTECT,
        related_name='movements'
    )

    movement_type = models.CharField(
        max_length=20,
        choices=MOVEMENT_CHOICES
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    date = models.DateTimeField(auto_now_add=True)

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_stock_movements'
    )

    reason = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return (
            f"{self.item.name} - "
            f"{self.get_movement_type_display()} - "
            f"{self.quantity}"
        )



class EmployeeRecord(models.Model):
    EMPLOYMENT_TYPE_CHOICES = [
        ('permanent', 'Permanent'),
        ('temporary', 'Temporary'),
        ('undecided', 'Not Classified'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name='employee_record'
    )

    employment_type = models.CharField(
        max_length=20,
        choices=EMPLOYMENT_TYPE_CHOICES,
        default='undecided'
    )

    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['user__username']

    def __str__(self):
        return f"{self.user.username} - {self.get_employment_type_display()}"


    
class EmployeeAllowance(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending Admin Approval"),
        ("approved", "Approved"),
        ("paid", "Paid"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]

    employee = models.ForeignKey(
        EmployeeRecord,
        on_delete=models.PROTECT,
        related_name="allowances",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    advance_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Advance already paid to employee")

    allowance_date = models.DateField()
    description = models.CharField(max_length=255)

    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )

    paid_at = models.DateField(null=True, blank=True)

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recorded_employee_allowances",
    )

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_employee_allowances",
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    rejection_reason = models.TextField(blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-allowance_date", "-id"]

    def __str__(self):
        return (
            f"{self.employee.user.username} - "
            f"{self.amount} ETB - {self.get_status_display()}"
        )


class OfficeReceipt(models.Model):
    TRANSACTION_TYPES = [
        ("money_in", "Money Received"),
        ("money_out", "Money Paid"),
    ]

    PAYMENT_METHODS = [
        ("cash", "Cash"),
        ("bank", "Bank Transfer"),
        ("mobile", "Mobile Money"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending Approval"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]

    receipt_number = models.CharField(max_length=50, unique=True)
    transaction_date = models.DateField()
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES,
    )
    party_name = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        default="cash",
    )
    purpose = models.TextField()
    department = models.CharField(max_length=100, default="Office")

    booking = models.ForeignKey(
        "Booking",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="office_receipts",
    )

    expense = models.ForeignKey(
        "Expense",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="office_receipts",
    )

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="recorded_office_receipts",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_office_receipts",
    )

    approved_at = models.DateTimeField(null=True, blank=True)

    attachment = models.FileField(
        upload_to="office_receipts/%Y/%m/",
        null=True,
        blank=True,
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-transaction_date", "-id"]

    def __str__(self):
        return f"{self.receipt_number} - {self.amount} ETB"


class DailyCarRental(models.Model):
    STATUS_CHOICES = [
        ("reserved", "Reserved"),
        ("active", "Currently Rented"),
        ("returned", "Returned"),
        ("cancelled", "Cancelled"),
    ]

    booking = models.ForeignKey(
        "Booking",
        on_delete=models.PROTECT,
        related_name="car_rentals",
    )

    provider_name = models.CharField(max_length=200)
    provider_phone = models.CharField(max_length=30, blank=True)
    vehicle_type = models.CharField(max_length=100)
    vehicle_plate = models.CharField(max_length=50, blank=True)

    start_date = models.DateField()
    end_date = models.DateField()

    daily_rate = models.DecimalField(max_digits=12, decimal_places=2)
    total_rental_cost = models.DecimalField(max_digits=12, decimal_places=2)

    deposit_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    additional_charges = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="reserved",
    )

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="recorded_car_rentals",
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date", "-id"]

    @property
    def total_paid(self):
        from decimal import Decimal
        return self.deposit_paid + Decimal(str(self.amount_paid))

    @property
    def balance_due(self):
        from decimal import Decimal
        return (
            self.total_rental_cost
            + self.additional_charges
            - self.total_paid
        )

    def __str__(self):
        return f"{self.provider_name} - Booking #{self.booking_id}"



class EmployeeExpense(models.Model):
    CATEGORY_CHOICES = [
        ("monthly_salary", "Monthly Salary"),
        ("transport", "Transport"),
        ("food", "Food"),
        ("accommodation", "Accommodation"),
        ("communication", "Communication"),
        ("materials", "Materials"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("pending_review", "Pending Supervisor Review"),
        ("supervisor_reviewed", "Supervisor Reviewed"),
        ("supervisor_rejected", "Rejected by Supervisor"),
        ("approved", "Approved by Administrator"),
        ("admin_rejected", "Rejected by Administrator"),
        ("paid", "Paid"),
    ]

    employee = models.ForeignKey(
        EmployeeRecord,
        on_delete=models.PROTECT,
        related_name="employee_expenses",
    )

    expense_date = models.DateField()

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    description = models.TextField()

    receipt = models.FileField(
        upload_to="employee_expenses/%Y/%m/",
        null=True,
        blank=True,
    )

    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="recorded_employee_expenses",
    )

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="pending_review",
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_employee_expenses",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_employee_expenses",
    )

    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

    paid_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="paid_employee_expenses",
    )

    paid_at = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-expense_date", "-id"]

    def __str__(self):
        return (
            f"{self.employee.user.username} - "
            f"{self.amount} ETB - {self.get_status_display()}"
        )


# ──────────────────────────────────────────────
#  VEHICLE HISTORY
# ──────────────────────────────────────────────

class CompanyVehicle(models.Model):
    """A vehicle owned or long-term leased by the company."""

    VEHICLE_STATUS = [
        ("active", "Active"),
        ("maintenance", "Under Maintenance"),
        ("retired", "Retired"),
    ]

    plate_number = models.CharField(max_length=50, unique=True)
    make = models.CharField(max_length=100, help_text="e.g. Isuzu")
    model = models.CharField(max_length=100, help_text="e.g. NPR")
    year = models.PositiveIntegerField(null=True, blank=True)
    vehicle_type = models.CharField(max_length=100, blank=True, help_text="e.g. Truck, Van")
    current_km = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text="Current odometer reading in kilometres"
    )
    status = models.CharField(max_length=20, choices=VEHICLE_STATUS, default="active")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["plate_number"]

    def __str__(self):
        return f"{self.plate_number} — {self.make} {self.model}"


class VehicleFuelLog(models.Model):
    """Record every fuel fill-up for a company vehicle."""

    vehicle = models.ForeignKey(
        CompanyVehicle, on_delete=models.PROTECT, related_name="fuel_logs"
    )
    date = models.DateField()
    odometer_km = models.DecimalField(
        max_digits=12, decimal_places=2,
        help_text="Odometer reading at time of fill-up"
    )
    litres = models.DecimalField(max_digits=10, decimal_places=2)
    cost_per_litre = models.DecimalField(max_digits=10, decimal_places=2)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    fuel_station = models.CharField(max_length=200, blank=True)
    recorded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="fuel_logs"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.vehicle.plate_number} fuel — {self.date}"


class VehicleRepairLog(models.Model):
    """Record repairs and maintenance done on a company vehicle."""

    REPAIR_TYPES = [
        ("repair", "Repair"),
        ("oil_change", "Oil Change"),
        ("tyre", "Tyre Service"),
        ("battery", "Battery"),
        ("brake", "Brake Service"),
        ("service", "Scheduled Service"),
        ("other", "Other"),
    ]

    vehicle = models.ForeignKey(
        CompanyVehicle, on_delete=models.PROTECT, related_name="repair_logs"
    )
    date = models.DateField()
    repair_type = models.CharField(max_length=30, choices=REPAIR_TYPES)
    description = models.TextField()
    odometer_km = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Odometer reading when the service was done"
    )
    cost = models.DecimalField(max_digits=12, decimal_places=2)
    garage_name = models.CharField(max_length=200, blank=True)
    next_service_km = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Odometer reading at which the next service is due"
    )
    next_service_date = models.DateField(
        null=True, blank=True,
        help_text="Scheduled date for the next service"
    )
    receipt = models.FileField(
        upload_to="vehicle_repairs/%Y/%m/", null=True, blank=True
    )
    recorded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="repair_logs"
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return (
            f"{self.vehicle.plate_number} — "
            f"{self.get_repair_type_display()} — {self.date}"
        )


# ──────────────────────────────────────────────
#  ATTENDANCE
# ──────────────────────────────────────────────

class AttendanceRecord(models.Model):
    employee = models.ForeignKey(
        EmployeeRecord, on_delete=models.PROTECT, related_name='attendance'
    )
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='recorded_attendance'
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', 'employee']
        unique_together = [['employee', 'date']]

    def __str__(self):
        return f"{self.employee.user.username} - {self.date}"


# ──────────────────────────────────────────────
#  SUPERVISOR DAILY REPORT
# ──────────────────────────────────────────────

class SupervisorDailyReport(models.Model):
    supervisor = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name='daily_reports'
    )
    report_date = models.DateField()
    jobs_completed = models.IntegerField(default=0)
    jobs_pending = models.IntegerField(default=0)
    jobs_delayed = models.IntegerField(default=0)
    employees_present = models.TextField(
        blank=True, help_text="Names of employees present today"
    )
    employees_attended_count = models.IntegerField(
        default=0, help_text="Number of employees who attended today"
    )
    daily_expense_total = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text="Total daily job expenses in ETB"
    )
    vehicles_used = models.TextField(blank=True, help_text="Vehicles used today")
    materials_used = models.TextField(blank=True)
    problems_complaints = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-report_date']
        unique_together = [['supervisor', 'report_date']]

    def __str__(self):
        return f"Daily Report — {self.supervisor.username} — {self.report_date}"


class CompanyDocument(models.Model):
    """Singleton settings for company-wide document branding:
    the scanned signature and company stamp applied to proforma
    invoices and letterheads."""

    signature_image = models.FileField(
        upload_to="company/signature/",
        null=True,
        blank=True,
        help_text="Scanned authorized signature image (PNG/JPG).",
    )
    stamp_image = models.FileField(
        upload_to="company/stamp/",
        null=True,
        blank=True,
        help_text="Scanned company stamp / seal image (PNG, ideally transparent).",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company Document Settings"
        verbose_name_plural = "Company Document Settings"

    def __str__(self):
        return "Company Document Settings"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
