ETIOMOVERS - BATCH 1: EMPLOYEE MANAGEMENT, JOB ASSIGNMENT AND ALLOWANCES

This bundle adds a separate workflow module and new templates. It does not replace
core/views.py, existing templates, the database, bookings, expenses or store data.

BEFORE STARTING
1. Keep the existing db.sqlite3.
2. Make a copy of db.sqlite3 as a backup before applying migrations.
3. Copy the files in this bundle into your existing project as described below.

A. COPY PYTHON FILES
Copy:
  core/workflow_forms.py  -> <project>/core/workflow_forms.py
  core/workflow_views.py  -> <project>/core/workflow_views.py

B. COPY TEMPLATES
Copy all *.html files in this bundle's templates folder into the same template
folder that currently contains your home.html and employee_dashboard.html.
Do not overwrite existing templates. These are new filenames.

C. EDIT core/models.py (make only the following changes)

1. In class Booking, add this field after the existing date/status fields or near
   the other Booking fields:

    assigned_employees = models.ManyToManyField(
        "EmployeeRecord",
        blank=True,
        related_name="assigned_bookings",
    )

2. In Booking.save(), change the balance assignment from:

    self.balance = self.total_price + self.extra

   to:

    self.balance = (self.total_price or 0) + (self.extra or 0) - (self.advance or 0)

   This matches the existing edit-booking calculation and represents the amount
   still outstanding after the advance payment.

3. In EmployeeAllowance.STATUS_CHOICES, use:

    STATUS_CHOICES = [
        ("pending", "Pending Admin Approval"),
        ("approved", "Approved"),
        ("paid", "Paid"),
        ("rejected", "Rejected"),
        ("cancelled", "Cancelled"),
    ]

4. In EmployeeAllowance, add these fields after approved status/paid_at fields:

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_employee_allowances",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)

Do not add a second EmployeeRecord or EmployeeAllowance class. They already exist.

Before deploying or sharing the site publicly, also remove any URL patterns for
`fix-user/` and `setup-admin/` if they are still present in core/urls.py. These
old utilities contain hard-coded account credentials and must not remain exposed.
Rotate any account passwords that were previously hard-coded in the source.

D. EDIT core/urls.py

1. Add this import with the other imports:

    from . import workflow_views

2. Add these seven patterns inside urlpatterns, before the final closing ]:

    path("employees/", workflow_views.employee_directory, name="employee_directory"),
    path("employees/<int:employee_id>/edit/", workflow_views.employee_edit, name="employee_edit"),
    path("allowances/", workflow_views.allowance_list, name="allowance_list"),
    path("allowances/new/", workflow_views.allowance_create, name="allowance_create"),
    path("allowances/<int:allowance_id>/action/", workflow_views.allowance_action, name="allowance_action"),
    path("bookings/<int:booking_id>/assign-employees/", workflow_views.assign_booking_employees, name="assign_booking_employees"),
    path("my-jobs/", workflow_views.my_jobs, name="my_jobs"),

Keep all existing URL patterns. Do not add these patterns twice.

E. MIGRATIONS AND CHECKS
After saving the changes, run these commands from the project root:

    python manage.py check
    python manage.py makemigrations core
    python manage.py migrate
    python manage.py check

Expected new migration changes:
- Booking: add assigned_employees relation
- EmployeeAllowance: add approval fields and extend status choices

Do not run migrate if check or makemigrations shows an error. Share the full error first.

F. URLS TO TEST AFTER MIGRATION
- /employees/                  Admin and Supervisor
- /employees/<id>/edit/        Admin only
- /allowances/                 Admin, Supervisor; employees see their own
- /allowances/new/             Admin and Supervisor
- /bookings/<id>/assign-employees/  Admin and Supervisor
- /my-jobs/                    Employee only

LIMITATIONS / NEXT BATCH
- Allowance amounts are manually entered. Do not auto-calculate until management
  confirms the amount per completed job and any permanent/temporary differences.
- The current model has no job assignment history/audit log; this first version
  stores the current assigned employees.
- Employee expenses and supervisor daily reports are not included in this batch.
- Receipt management, rental workflows and reporting integration remain separate
  batches. Do not count OfficeReceipt and DailyCarRental in financial reports yet.
