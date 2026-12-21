from django.urls import path, include
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views
from . import workflow_views
from . import views
from . import employee_expense_views
from . import office_receipt_views
from . import car_rental_views
from . import vehicle_views
from . import attendance_views
from . import document_views


urlpatterns = [
    # Login and home
    path("login/", views.login_view, name="login"),
    path("", views.home, name="root"),
    path("home/", RedirectView.as_view(url="/login/"), name="home"),

    # Booking management
    path("add-booking/", views.add_booking, name="add_booking"),
    path("edit-booking/<int:id>/", views.edit_booking, name="edit_booking"),
    path("delete-booking/<int:id>/", views.delete_booking, name="delete_booking"),

    # Expense management
    path("add-expense/", views.add_expense, name="add_expense"),
    path("edit-expense/<int:id>/", views.edit_expense, name="edit_expense"),
    path("delete-expense/<int:id>/", views.delete_expense, name="delete_expense"),
    path("monthly-expense/", views.add_monthly_expense, name="add_monthly_expense"),
    path("daily-expense-report/", views.daily_expense_report, name="daily_expense_report"),
    path("monthly-expense-report/", views.monthly_expense_report, name="monthly_expense_report"),

    # Reports (admin only)
    path("reports/", views.reports, name="reports"),
    path("profit-loss/", views.profit_loss, name="profit_loss"),
    path("profit-details/<int:month>/", views.profit_details, name="profit_details"),

    # Booking summaries
    path("upcoming-bookings/", views.upcoming_bookings, name="upcoming_bookings"),
    path("completed-moves/", views.completed_moves, name="completed_moves"),
    path("business-rule/", views.business_rule, name="business_rule"),

    # Dashboards
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("employee-dashboard/", views.employee_dashboard, name="employee_dashboard"),
    path("supervisor-dashboard/", views.supervisor_dashboard, name="supervisor_dashboard"),

    # Employee pages
    path("employee-monthly-expense/", views.employee_monthly_expense, name="employee_monthly_expense"),
    path("employee-daily-expense/", views.employee_daily_expense, name="employee_daily_expense"),
    path("employee-business-rule/", views.employee_business_rule, name="employee_business_rule"),
    path("total-progress/", views.total_progress, name="total_progress"),

    # Store management
    path("store/<str:store_type>/", views.store_dashboard, name="store_dashboard"),
    path("store/<str:store_type>/add-item/", views.add_store_item, name="add_store_item"),
    path("store/<str:store_type>/movement/<int:item_id>/", views.store_movement, name="store_movement"),

    # Authentication
    path("accounts/", include("django.contrib.auth.urls")),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    # Employee management
    path("employees/", workflow_views.employee_directory, name="employee_directory"),
    path("employees/<int:employee_id>/edit/", workflow_views.employee_edit, name="employee_edit"),

    # Employee allowances
    path("allowances/", workflow_views.allowance_list, name="allowance_list"),
    path("allowances/new/", workflow_views.allowance_create, name="allowance_create"),
    path("allowances/<int:allowance_id>/action/", workflow_views.allowance_action, name="allowance_action"),

    # Job assignments
    path("bookings/<int:booking_id>/assign-employees/", workflow_views.assign_booking_employees, name="assign_booking_employees"),
    path("my-jobs/", workflow_views.my_jobs, name="my_jobs"),

    # Employee expenses
    path("employee-expenses/", employee_expense_views.employee_expense_list, name="employee_expense_list"),
    path("employee-expenses/new/", employee_expense_views.employee_expense_create, name="employee_expense_create"),
    path("employee-expenses/<int:expense_id>/action/", employee_expense_views.employee_expense_action, name="employee_expense_action"),
    path("supervisor-daily-report/", employee_expense_views.supervisor_daily_report, name="supervisor_daily_report"),

    # Office Receipts (Dereseg)
    path("receipts/", office_receipt_views.receipt_list, name="receipt_list"),
    path("receipts/new/", office_receipt_views.receipt_create, name="receipt_create"),
    path("receipts/<int:receipt_id>/", office_receipt_views.receipt_detail, name="receipt_detail"),
    path("receipts/<int:receipt_id>/action/", office_receipt_views.receipt_action, name="receipt_action"),

    # Daily Car Rentals
    path("rentals/", car_rental_views.rental_list, name="rental_list"),
    path("rentals/new/", car_rental_views.rental_create, name="rental_create"),
    path("rentals/<int:rental_id>/edit/", car_rental_views.rental_edit, name="rental_edit"),
    path("rentals/<int:rental_id>/payment/", car_rental_views.rental_payment, name="rental_payment"),

    # Vehicle History
    path("vehicles/", vehicle_views.vehicle_list, name="vehicle_list"),
    path("vehicles/new/", vehicle_views.vehicle_create, name="vehicle_create"),
    path("vehicles/<int:vehicle_id>/", vehicle_views.vehicle_detail, name="vehicle_detail"),
    path("vehicles/<int:vehicle_id>/edit/", vehicle_views.vehicle_edit, name="vehicle_edit"),
    path("vehicles/<int:vehicle_id>/fuel/", vehicle_views.fuel_log_create, name="fuel_log_create"),
    path("vehicles/<int:vehicle_id>/repair/", vehicle_views.repair_log_create, name="repair_log_create"),
    path("vehicle-history/", vehicle_views.vehicle_history, name="vehicle_history"),

    # Attendance
    path("attendance/", attendance_views.attendance_list, name="attendance_list"),
    path("attendance/checkin/", attendance_views.attendance_checkin, name="attendance_checkin"),
    path("attendance/checkout/", attendance_views.attendance_checkout, name="attendance_checkout"),
    path("attendance/manage/", attendance_views.attendance_manage, name="attendance_manage"),

    # Supervisor Daily Report
    path("supervisor-report/submit/", workflow_views.supervisor_report_submit, name="supervisor_report_submit"),
    path("supervisor-report/list/", workflow_views.supervisor_report_list, name="supervisor_report_list"),

    # Documents
    path("invoice/<int:booking_id>/", document_views.proforma_invoice, name="proforma_invoice"),
    path("letterhead/", document_views.letterhead_preview, name="letterhead_preview"),
    path('login/', views.login_view, name='login'),
]
