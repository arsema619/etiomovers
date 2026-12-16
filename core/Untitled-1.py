
from django.urls import path, include
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [
    # Login and home
    path("login/", views.login_view, name="login"),
    path("", views.home, name="root"),
    path(
        "home/",
        RedirectView.as_view(url="/login/"),
        name="home",
    ),

    # Booking management
    path("add-booking/", views.add_booking, name="add_booking"),
    path(
        "edit-booking/<int:id>/",
        views.edit_booking,
        name="edit_booking",
    ),
    path(
        "delete-booking/<int:id>/",
        views.delete_booking,
        name="delete_booking",
    ),

    # Expense management
    path("add-expense/", views.add_expense, name="add_expense"),
    path(
        "edit-expense/<int:id>/",
        views.edit_expense,
        name="edit_expense",
    ),
    path(
        "delete-expense/<int:id>/",
        views.delete_expense,
        name="delete_expense",
    ),
    path(
        "monthly-expense/",
        views.add_monthly_expense,
        name="add_monthly_expense",
    ),
    path(
        "daily-expense-report/",
        views.daily_expense_report,
        name="daily_expense_report",
    ),
    path(
        "monthly-expense-report/",
        views.monthly_expense_report,
        name="monthly_expense_report",
    ),

    # Reports
    path("reports/", views.reports, name="reports"),
    path("profit-loss/", views.profit_loss, name="profit_loss"),
    path(
        "profit-details/<int:month>/",
        views.profit_details,
        name="profit_details",
    ),

    # Booking summaries and business rules
    path(
        "upcoming-bookings/",
        views.upcoming_bookings,
        name="upcoming_bookings",
    ),
    path(
        "completed-moves/",
        views.completed_moves,
        name="completed_moves",
    ),
    path(
        "business-rule/",
        views.business_rule,
        name="business_rule",
    ),

    # Dashboards
    path(
        "admin-dashboard/",
        views.admin_dashboard,
        name="admin_dashboard",
    ),
    path(
        "employee-dashboard/",
        views.employee_dashboard,
        name="employee_dashboard",
    ),
    path(
        "supervisor-dashboard/",
        views.supervisor_dashboard,
        name="supervisor_dashboard",
    ),

    # Employee pages
    path(
        "employee-monthly-expense/",
        views.employee_monthly_expense,
        name="employee_monthly_expense",
    ),
    path(
        "employee-daily-expense/",
        views.employee_daily_expense,
        name="employee_daily_expense",
    ),
    path(
        "employee-business-rule/",
        views.employee_business_rule,
        name="employee_business_rule",
    ),
    path(
        "total-progress/",
        views.total_progress,
        name="total_progress",
    ),

    # Store management
    path(
        "store/<str:store_type>/",
        views.store_dashboard,
        name="store_dashboard",
    ),
    path(
        "store/<str:store_type>/add-item/",
        views.add_store_item,
        name="add_store_item",
    ),
    path(
        "store/<str:store_type>/movement/<int:item_id>/",
        views.store_movement,
        name="store_movement",
    ),

    # Authentication
    path(
        "accounts/",
        include("django.contrib.auth.urls"),
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # Existing account utility endpoints
    path("fix-user/", views.fix_user, name="fix_user"),
    path("setup-admin/", views.setup_admin, name="setup_admin"),
]
