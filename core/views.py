from django.shortcuts import render, redirect
from .models import Booking
from django.db.models import Sum
from datetime import date, timedelta
from .models import Expense
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Booking, Expense, MonthlyExpense, BusinessRule
from django.db.models import Sum
from django.shortcuts import render
from .models import Booking, Expense
from django.contrib.auth import authenticate, login
from datetime import date
from .models import Profile
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.cache import never_cache



# ADD BOOKING (keep this)

@login_required
def add_booking(request):

    if request.method == 'POST':
        total_price = float(request.POST.get('total_price') or 0)
        extra = float(request.POST.get('extra') or 0)

        Booking.objects.create(
            customer_name=request.POST['customer_name'],
            phone=request.POST['phone'],
            office_phone=request.POST.get('office_phone', '0973161615'),
            from_location=request.POST['from_location'],
            to_location=request.POST['to_location'],
            time=request.POST['time'],
            total_price=total_price,
            advance=0,
            extra=extra,
            date=request.POST['date'],
            status='Pending',
        )

        try:
            role = request.user.profile.role
        except Exception:
            role = ''
        if role == 'admin':
            return redirect('/admin-dashboard/')
        elif role == 'supervisor':
            return redirect('/supervisor-dashboard/')
        return redirect('/employee-dashboard/')

    return render(request, 'add_booking.html')






@login_required
def add_expense(request):

    bookings = Booking.objects.all()

    if request.method == 'POST':

        booking = Booking.objects.get(
            id=request.POST['booking']
        )

        labor = float(request.POST['labor'] or 0)

        packers = float(request.POST['packers'] or 0)

        supervisor = float(request.POST['supervisor'] or 0)

        driver = float(request.POST['driver'] or 0)

        stairs = float(request.POST['stairs'] or 0)


        derdare = int (request.POST['derdare'] or 0)

        night = int(request.POST['night'] or 0)

        long_way = int(request.POST['long_way'] or 0)

        carpenter = int( request.POST['carpenter'] or 0)



        additional = float(request.POST['additional'] or 0)

        total = (
            labor +
            packers +
            supervisor +
            driver +
            stairs +
            derdare +
           night +
           long_way +
           carpenter +
            additional 
            
        )

        Expense.objects.create(

            booking=booking,

            labor=labor,

            packers=packers,

            supervisor=supervisor,

            driver=driver,

            stairs=stairs,
    
        
             derdare=derdare,

             night=night,

             long_way=long_way,

            carpenter=carpenter,

            additional=additional,

            

            total=round(total, 2),

            date=request.POST['date']
        )

        # Redirect to the correct dashboard based on role
        try:
            role = request.user.profile.role
        except Exception:
            role = ''
        if role == 'admin':
            return redirect('/admin-dashboard/')
        elif role == 'supervisor':
            return redirect('/supervisor-dashboard/')
        return redirect('/employee-dashboard/')

    return render(
        request,
        'add_expense.html',
        {
            'bookings': bookings
        }
    )


@login_required
def edit_booking(request, id):

    booking = Booking.objects.get(id=id)

    if request.method == 'POST':

        booking.customer_name = request.POST['customer_name']
        booking.phone = request.POST['phone']
        booking.from_location = request.POST['from_location']
        booking.to_location = request.POST['to_location']

        booking.total_price = float(request.POST.get('total_price') or 0)
        booking.extra = float(request.POST.get('extra') or 0)
        booking.balance = booking.total_price + booking.extra

        booking.date = request.POST['date']
        booking.status = request.POST['status']
        booking.office_phone = request.POST.get('office_phone', booking.office_phone)

        booking.save()

        try:
            role = request.user.profile.role
        except Exception:
            role = ''
        if role == 'admin':
            return redirect('/admin-dashboard/')
        elif role == 'supervisor':
            return redirect('/supervisor-dashboard/')
        return redirect('/employee-dashboard/')

    return render(
        request,
        'edit_booking.html',
        {
            'booking': booking
        }
    )

@login_required
def delete_booking(request, id):
    from django.db.models import ProtectedError

    booking = get_object_or_404(Booking, id=id)

    # Which protected records still reference this booking?
    attached = []
    if booking.car_rentals.exists():
        attached.append(f"{booking.car_rentals.count()} car rental record(s)")
    try:
        if booking.office_receipts.exists():
            attached.append(f"{booking.office_receipts.count()} office receipt(s)")
    except Exception:
        pass

    if attached:
        messages.error(
            request,
            "Cannot delete this booking because it has "
            + ", ".join(attached)
            + " attached. Delete or reassign them first (Car Rentals / Office Receipts), then delete the booking."
        )
    else:
        try:
            booking.delete()
            messages.success(request, "Booking deleted successfully.")
        except ProtectedError:
            messages.error(
                request,
                "Cannot delete this booking: other protected records reference it."
            )

    try:
        role = request.user.profile.role
    except Exception:
        role = ''
    if role == 'admin':
        return redirect('/admin-dashboard/')
    elif role == 'supervisor':
        return redirect('/supervisor-dashboard/')
    return redirect('/employee-dashboard/')


@login_required
def reports(request):
    # Financial reports are restricted to administrators
    _r = getattr(getattr(request.user, 'profile', None), 'role', None)
    if _r != 'admin':
        messages.error(request, "Financial reports are restricted to administrators.")
        return redirect('/supervisor-dashboard/' if _r == 'supervisor' else '/employee-dashboard/')

    bookings = Booking.objects.all()
    expenses = Expense.objects.all()
    monthly_expenses = MonthlyExpense.objects.all()

    today = date.today()

    def _income(qs):
        return qs.aggregate(v=Sum('total_price'))['v'] or 0

    def _expense(qs):
        return qs.aggregate(v=Sum('total'))['v'] or 0

    def _monthly(qs):
        return qs.aggregate(v=Sum('total'))['v'] or 0

    # DAILY
    daily_income = _income(bookings.filter(date=today))
    daily_expense = _expense(expenses.filter(date=today))
    daily_monthly = _monthly(monthly_expenses.filter(month=today.month, year=today.year)) if hasattr(MonthlyExpense, 'year') else 0
    daily_profit = daily_income - daily_expense

    # WEEKLY
    week_ago = today - timedelta(days=7)
    weekly_income = _income(bookings.filter(date__gte=week_ago))
    weekly_expense = _expense(expenses.filter(date__gte=week_ago))
    weekly_profit = weekly_income - weekly_expense

    # MONTHLY
    monthly_income = _income(bookings.filter(date__month=today.month, date__year=today.year))
    monthly_expense_total = _expense(expenses.filter(date__month=today.month, date__year=today.year))
    monthly_monthly = _monthly(monthly_expenses.filter(month=today.month))
    monthly_profit = monthly_income - monthly_expense_total - monthly_monthly

    # YEARLY
    yearly_income = _income(bookings.filter(date__year=today.year))
    yearly_expense = _expense(expenses.filter(date__year=today.year))
    yearly_monthly = _monthly(monthly_expenses.all())
    yearly_profit = yearly_income - yearly_expense - yearly_monthly

    completed_moves = bookings.filter(status='Completed').count()

    return render(request, 'reports.html', {
        'daily_income': daily_income,
        'daily_expense': daily_expense,
        'daily_profit': daily_profit,

        'weekly_income': weekly_income,
        'weekly_expense': weekly_expense,
        'weekly_profit': weekly_profit,

        'monthly_income': monthly_income,
        'monthly_expense': monthly_expense_total + monthly_monthly,
        'monthly_profit': monthly_profit,

        'yearly_income': yearly_income,
        'yearly_expense': yearly_expense + yearly_monthly,
        'yearly_profit': yearly_profit,

        'completed_moves': completed_moves,
    })

@login_required
def edit_expense(request, id):
    expense = Expense.objects.get(id=id)

    if request.method == 'POST':
        expense.labor = float(request.POST.get('labor') or 0)
        expense.packers = float(request.POST.get('packers') or 0)
        expense.driver = float(request.POST.get('driver') or 0)
        expense.supervisor = float(request.POST.get('supervisor') or 0)
        expense.stairs = float(request.POST.get('stairs') or 0)
        expense.derdare = int(request.POST.get('derdare') or 0)
        expense.night = int(request.POST.get('night') or 0)
        expense.long_way = int(request.POST.get('long_way') or 0)
        expense.carpenter = int(request.POST.get('carpenter') or 0)
        expense.additional = float(request.POST.get('additional') or 0)
        expense.date = request.POST['date']
        expense.total = round(
            expense.labor + expense.packers + expense.driver +
            expense.supervisor + expense.stairs + expense.derdare +
            expense.night + expense.long_way + expense.carpenter +
            expense.additional, 2
        )
        expense.save()
        return redirect('/admin-dashboard/')

    return render(request, 'edit_expense.html', {'expense': expense})


def delete_expense(request, id):
    expense = Expense.objects.get(id=id)

    expense.delete()

    return redirect('/')





def upcoming_bookings(request):

    today = date.today()
    tomorrow = today + timedelta(days=1)

    # Optional filter: ?status=pending, ?status=all, ?date=today
    status_filter = request.GET.get('status', '').strip().lower()
    date_filter = request.GET.get('date', '').strip()

    bookings = Booking.objects.all().order_by('date')

    if status_filter == 'pending':
        bookings = bookings.filter(status__iexact='Pending')
        page_title = 'Pending Bookings'
    elif status_filter == 'today':
        bookings = bookings.filter(date=today).exclude(status__iexact='Completed')
        page_title = "Today's Bookings"
    elif status_filter == 'all':
        page_title = 'All Bookings'
    else:
        bookings = bookings.exclude(status__iexact='Completed')
        page_title = 'Upcoming Bookings'

    context = {
        'bookings': bookings,
        'today': today,
        'tomorrow': tomorrow,
        'page_title': page_title,
    }

    return render(request, 'upcoming_bookings.html', context)


@login_required
def completed_moves(request):

    today = date.today()

    bookings = Booking.objects.filter(
        status__iexact='completed',
        completed_at=today
    )

    return render(request, 'completed_moves.html', {
        'bookings': bookings,
        'today': today,
    })

from datetime import date
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Booking



@login_required
def business_rule(request):

    rule, created = BusinessRule.objects.get_or_create(id=1)

    if request.method == 'POST':
        rule.content = request.POST.get('content', '')
        rule.save()

    return render(request, 'business_rule.html', {
        'rule': rule
    })



@login_required
def add_monthly_expense(request):
    from .models import MonthlyExpense

    role = getattr(getattr(request.user, 'profile', None), 'role', None)

    if role != 'admin':
        messages.error(request, "Only administrators can access this page.")
        return redirect(
            '/supervisor-dashboard/' if role == 'supervisor'
            else '/employee-dashboard/'
        )

    if request.method == 'POST':
        month = int(request.POST['month'])
        year = int(request.POST['year'])

        fuel = int(request.POST.get('fuel') or 0)
        repair = int(request.POST.get('repair') or 0)
        oil = int(request.POST.get('oil') or 0)
        office_rent = int(request.POST.get('office_rent') or 0)
        payment = float(request.POST.get('payment') or 0)
        other = int(request.POST.get('other') or 0)

        total = fuel + repair + oil + office_rent + payment + other

        MonthlyExpense.objects.create(
            month=month,
            year=year,
            fuel=fuel,
            repair=repair,
            oil=oil,
            office_rent=office_rent,
            house_rent=0,
            payment=payment,
            other=other,
            total=total,
        )

        messages.success(request, "Monthly expense saved successfully.")
        return redirect('/monthly-expense/')

    monthly_expenses = MonthlyExpense.objects.all().order_by(
        '-year', '-month', '-id'
    )

    return render(request, 'monthly_expense.html', {
        'monthly_expenses': monthly_expenses
    })



from django.shortcuts import render
from django.db.models import Sum, F
from .models import Booking, Expense, MonthlyExpense

def profit_loss(request):

    # Financial reports are restricted to administrators
    _r = getattr(getattr(request.user, 'profile', None), 'role', None)
    if _r != 'admin':
        messages.error(request, "Financial reports are restricted to administrators.")
        return redirect('/supervisor-dashboard/' if _r == 'supervisor' else '/employee-dashboard/')

    months = [
        (1, "January"), (2, "February"), (3, "March"),
        (4, "April"), (5, "May"), (6, "June"),
        (7, "July"), (8, "August"), (9, "September"),
        (10, "October"), (11, "November"), (12, "December"),
    ]

    month = request.GET.get("month")
    week = request.GET.get("week")

    context = {
        "months": months,
        "selected_month": None,
    }

    if not month:
        return render(request, "profit_loss.html", context)

    month = int(month)

    bookings = Booking.objects.filter(date__month=month)
    expenses = Expense.objects.filter(booking__date__month=month)

    if week:
        week = int(week)

        if week == 1:
            bookings = bookings.filter(date__day__gte=1, date__day__lte=7)
            expenses = expenses.filter(booking__date__day__gte=1, booking__date__day__lte=7)

        elif week == 2:
            bookings = bookings.filter(date__day__gte=8, date__day__lte=14)
            expenses = expenses.filter(booking__date__day__gte=8, booking__date__day__lte=14)

        elif week == 3:
            bookings = bookings.filter(date__day__gte=15, date__day__lte=21)
            expenses = expenses.filter(booking__date__day__gte=15, booking__date__day__lte=21)

        elif week == 4:
            bookings = bookings.filter(date__day__gte=22)
            expenses = expenses.filter(booking__date__day__gte=22)

    # INCOME = total_price + extra (same as balance)
    total_income = sum((b.total_price or 0) + (b.extra or 0) for b in bookings)

    # DAILY EXPENSE
    daily_expense_total = expenses.aggregate(
        total=Sum("total")
    )["total"] or 0

    # MONTHLY EXPENSE for this month
    monthly_expense_total = MonthlyExpense.objects.filter(
        month=month
    ).aggregate(
        total=Sum("total")
    )["total"] or 0

    total_expense = daily_expense_total + monthly_expense_total

    total_profit = total_income - total_expense

    context.update({
        "selected_month": month,
        "selected_month_name": dict(months).get(month),
        "bookings": bookings,
        "total_income": total_income,
        "total_expense": total_expense,
        "daily_expense_total": daily_expense_total,
        "monthly_expense_total": monthly_expense_total,
        "total_profit": total_profit,
    })

    return render(request, "profit_loss.html", context)


@login_required
def profit_details(request, month):

    # Financial reports are restricted to administrators
    _r = getattr(getattr(request.user, 'profile', None), 'role', None)
    if _r != 'admin':
        messages.error(request, "Financial reports are restricted to administrators.")
        return redirect('/supervisor-dashboard/' if _r == 'supervisor' else '/employee-dashboard/')

    from django.db.models import Sum, F
    from .models import Booking, Expense, MonthlyExpense

    months = {
        1: 'January', 2: 'February', 3: 'March', 4: 'April',
        5: 'May', 6: 'June', 7: 'July', 8: 'August',
        9: 'September', 10: 'October', 11: 'November', 12: 'December',
    }

    month_name = months.get(month)

    bookings = Booking.objects.filter(date__month=month)

    # INCOME = total_price + extra (same as balance)
    total_income = bookings.aggregate(
        total=Sum(F('total_price') + F('extra'))
    )['total'] or 0

    daily_expense = Expense.objects.filter(
        date__month=month
    ).aggregate(
        Sum('total')
    )['total__sum'] or 0

    monthly_expense = MonthlyExpense.objects.filter(
        month=month
    ).aggregate(
        Sum('total')
    )['total__sum'] or 0

    total_expense = (
        daily_expense +
        monthly_expense
    )

    total_profit = (
        total_income -
        total_expense
    )

    return render(
        request,
        'profit_details.html',
        {
            'month_name': month_name,
            'bookings': bookings,
            'total_income': total_income,
            'total_expense': total_expense,
            'total_profit': total_profit,
        }
    )






@login_required
def daily_expense_report(request):

    # Financial reports are restricted to administrators
    _r = getattr(getattr(request.user, 'profile', None), 'role', None)
    if _r != 'admin':
        messages.error(request, "Financial reports are restricted to administrators.")
        return redirect('/supervisor-dashboard/' if _r == 'supervisor' else '/employee-dashboard/')

    expenses = Expense.objects.all().order_by('-date')

    return render(
        request,
        'daily_expense_report.html',
        {
            'expenses': expenses
        }
    )


@login_required
def monthly_expense_report(request):

    # Financial reports are restricted to administrators
    _r = getattr(getattr(request.user, 'profile', None), 'role', None)

    if _r != 'admin':
        messages.error(request, "Financial reports are restricted to administrators.")
        return redirect(
            '/supervisor-dashboard/' if _r == 'supervisor'
            else '/employee-dashboard/'
        )

    monthly_expenses = MonthlyExpense.objects.all().order_by(
        '-year', '-month', '-id'
    )

    return render(
        request,
        'monthly_expense_report.html',
        {
            'monthly_expenses': monthly_expenses
        }
    )


@login_required
def admin_dashboard(request):

    if request.user.profile.role != 'admin':
        return redirect('/employee-dashboard/')

    today = date.today()

    total_bookings = Booking.objects.filter(status='Pending').count()

    completed_moves = Booking.objects.filter(
    status__iexact='completed'
      ).count()

    total_progress = Booking.objects.filter(status='Completed').count()

    daily_expense = Expense.objects.filter(date=today).aggregate(
        v=Sum('total')
    )['v'] or 0

    monthly_expense = MonthlyExpense.objects.filter(
        month=today.month
    ).aggregate(v=Sum('total'))['v'] or 0

    total_income = Booking.objects.filter(
        date__year=today.year
    ).aggregate(v=Sum('total_price'))['v'] or 0

    total_expense_year = Expense.objects.filter(
        date__year=today.year
    ).aggregate(v=Sum('total'))['v'] or 0

    profit = total_income - total_expense_year

    from .models import OfficeReceipt, DailyCarRental
    pending_receipts = OfficeReceipt.objects.filter(status='pending').count()
    pending_allowances = 0
    try:
        from .models import EmployeeAllowance
        pending_allowances = EmployeeAllowance.objects.filter(status='pending').count()
    except Exception:
        pass

    return render(
        request,
        'admin_dashboard.html',
        {
            'total_bookings': total_bookings,
            'completed_moves': completed_moves,
            'daily_expense': daily_expense,
            'monthly_expense': monthly_expense,
            'profit': profit,
            'total_progress': total_progress,
            'pending_receipts': pending_receipts,
            'pending_allowances': pending_allowances,
        }
    )

@login_required
def employee_monthly_expense(request):
    from .models import MonthlyExpense

    role = getattr(getattr(request.user, 'profile', None), 'role', None)

    if role not in ('employee', 'supervisor'):
        messages.error(request, "This page is for employees and supervisors.")
        return redirect('/admin-dashboard/')

    if request.method == 'POST':
        month = int(request.POST['month'])
        year = int(request.POST['year'])

        fuel = int(request.POST.get('fuel') or 0)
        repair = int(request.POST.get('repair') or 0)
        oil = int(request.POST.get('oil') or 0)
        office_rent = int(request.POST.get('office_rent') or 0)
        payment = float(request.POST.get('payment') or 0)
        other = int(request.POST.get('other') or 0)

        total = fuel + repair + oil + office_rent + payment + other

        MonthlyExpense.objects.create(
            month=month,
            year=year,
            fuel=fuel,
            repair=repair,
            oil=oil,
            office_rent=office_rent,
            house_rent=0,
            payment=payment,
            other=other,
            total=total,
        )

        messages.success(request, "Monthly expense submitted successfully.")

        if role == 'supervisor':
            return redirect('/supervisor-dashboard/')

        return redirect('/employee-dashboard/')

    return render(request, 'employee_monthly_expense.html')



@login_required
def employee_daily_expense(request):

    bookings = Booking.objects.all()

    if request.method == 'POST':

        booking = Booking.objects.get(
            id=request.POST['booking']
        )

        labor = float(request.POST['labor'] or 0)
        packers = float(request.POST['packers'] or 0)
        supervisor = float(request.POST['supervisor'] or 0)
        driver = float(request.POST['driver'] or 0)
        stairs = float(request.POST['stairs'] or 0)

        derdare = int(request.POST['derdare'] or 0)
        night = int(request.POST['night'] or 0)
        long_way = int(request.POST['long_way'] or 0)
        carpenter = int(request.POST['carpenter'] or 0)

        additional = float(request.POST['additional'] or 0)

        total = (
            labor +
            packers +
            supervisor +
            driver +
            stairs +
            derdare +
            night +
            long_way +
            carpenter +
            additional
        )

        Expense.objects.create(
            booking=booking,
            labor=labor,
            packers=packers,
            supervisor=supervisor,
            driver=driver,
            stairs=stairs,
            derdare=derdare,
            night=night,
            long_way=long_way,
            carpenter=carpenter,
            additional=additional,
            total=round(total, 2),
            date=request.POST['date']
        )

        return redirect('/employee-daily-expense/')

    # Show today's expenses + running total
    today = date.today()

    expenses_today = Expense.objects.filter(date=today).order_by('-id')

    grand_total = expenses_today.aggregate(
        Sum('total')
    )['total__sum'] or 0

    return render(
        request,
        'add_expense.html',
        {
            'bookings': bookings,
            'expenses_today': expenses_today,
            'grand_total': grand_total,
            'today': today,
        }
    )


def home(request):
    return render(request, "home.html")



@login_required
def employee_business_rule(request):

    rule = BusinessRule.objects.first()

    return render(request, 'employee_business_rule.html', {
        'rule': rule
    })

@never_cache
@ensure_csrf_cookie
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        selected_role = request.POST.get("role", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:
            return render(request, "home.html", {
                "error": "Invalid username or password."
            })

        # Get the user's actual assigned role.
        try:
            actual_role = user.profile.role
        except Profile.DoesNotExist:
            return render(request, "home.html", {
                "error": "Your account has no assigned role. Please contact the administrator."
            })

        # The dropdown must match the role assigned to the account.
        if selected_role != actual_role:
            return render(request, "home.html", {
                "error": "The selected role does not match your account."
            })

        login(request, user)

        if actual_role == "admin":
            return redirect("/admin-dashboard/")

        if actual_role == "supervisor":
          return redirect("/supervisor-dashboard/")

        
        if actual_role == "employee":
            return redirect("/employee-dashboard/")

        from django.contrib.auth import logout
        logout(request)

        return render(request, "home.html", {
            "error": "Your account role is not recognized."
        })

    return render(request, "home.html")

@login_required
def total_progress(request):

    from datetime import date, timedelta

    today = date.today()

    bookings = Booking.objects.filter(
        status='Completed'
    ).order_by('-date')

    search_date = request.GET.get('search_date')

    filter_type = request.GET.get('filter')

    # SEARCH BY DATE
    if search_date:

        bookings = bookings.filter(
            date=search_date
        )

    # FILTERS
    elif filter_type == '1week':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=7)
        )

    elif filter_type == '2week':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=14)
        )

    elif filter_type == '3week':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=21)
        )

    elif filter_type == '1month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=30)
        )

    elif filter_type == '2month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=60)
        )

    elif filter_type == '3month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=90)
        )

    elif filter_type == '4month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=120)
        )

    elif filter_type == '5month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=150)
        )

    elif filter_type == '6month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=180)
        )

    elif filter_type == '7month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=210)
        )

    elif filter_type == '8month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=240)
        )

    elif filter_type == '9month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=270)
        )

    elif filter_type == '10month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=300)
        )

    elif filter_type == '11month':

        bookings = bookings.filter(
            date__gte=today - timedelta(days=330)
        )

    # TOTALS
    total_moves = bookings.count()

    total_income = 0

    total_balance = 0

    for booking in bookings:

        total_income += booking.total_price or 0

        total_balance += booking.balance or 0

    return render(

        request,

        'total_progress.html',

        {

            'bookings': bookings,

            'total_moves': total_moves,

            'total_income': total_income,

            'total_balance': total_balance,

        }

    )

from datetime import date
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Sum
from .models import Booking, Expense, MonthlyExpense

@login_required
def employee_dashboard(request):

    today = date.today()

    total_bookings = Booking.objects.filter(date=today).count()

    completed_moves = Booking.objects.filter(
        status__iexact='completed',
        completed_at=today
    ).count()

    # Attendance for today
    my_attendance = None
    try:
        from .models import AttendanceRecord
        emp = request.user.employee_record
        my_attendance = AttendanceRecord.objects.filter(
            employee=emp, date=today
        ).first()
    except Exception:
        pass

    return render(request, 'employee_dashboard.html', {
        'total_bookings': total_bookings,
        'completed_moves': completed_moves,
        'today': today,
        'my_attendance': my_attendance,
    })



from datetime import date

def get_completed_bookings(user):
    today = date.today()

    qs = Booking.objects.filter(status__iexact='completed')

    if not user.is_superuser:
        qs = qs.filter(date=today)

    return qs





@login_required
def supervisor_dashboard(request):
    from django.http import HttpResponseForbidden

    try:
        role = request.user.profile.role
    except Profile.DoesNotExist:
        return HttpResponseForbidden(
            "Your account has no assigned role."
        )

    if role != "supervisor":
        return HttpResponseForbidden(
            "Supervisor access only."
        )

    today = date.today()

    total_bookings = Booking.objects.count()
    pending_bookings = Booking.objects.filter(status__iexact="Pending").count()
    completed_today = Booking.objects.filter(
        status__iexact="Completed", completed_at=today
    ).count()

    # ETB total of today's job expenses
    today_expenses = Expense.objects.filter(date=today).select_related("booking")
    today_expense_total = today_expenses.aggregate(
        v=Sum('total'))['v'] or 0

    # Today's bookings detail list
    today_bookings = Booking.objects.filter(date=today).order_by('time')

    # Attendance records for today
    from .models import AttendanceRecord, EmployeeRecord, SupervisorDailyReport
    employee_count = EmployeeRecord.objects.filter(is_active=True).count()
    attendance_today = AttendanceRecord.objects.filter(
        date=today
    ).select_related('employee__user').order_by('employee__user__username')

    # Today's submitted daily report (vehicles used, materials, notes)
    todays_report = SupervisorDailyReport.objects.filter(
        supervisor=request.user, report_date=today
    ).first()
    report_submitted_today = todays_report is not None

    return render(
        request,
        "supervisor_dashboard.html",
        {
            "today": today,
            "total_bookings": total_bookings,
            "pending_bookings": pending_bookings,
            "completed_today": completed_today,
            "today_expenses": today_expenses,
            "today_expense_total": today_expense_total,
            "today_bookings": today_bookings,
            "attendance_today": attendance_today,
            "employee_count": employee_count,
            "todays_report": todays_report,
            "report_submitted_today": report_submitted_today,
        }
    )


from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from .models import StoreItem, StockMovement


def get_user_role(user):
    try:
        return user.profile.role
    except Profile.DoesNotExist:
        return None


@login_required
def store_dashboard(request, store_type):
    if store_type not in ("normal", "car"):
        return redirect("/employee-dashboard/")

    role = get_user_role(request.user)

    if role not in ("admin", "supervisor"):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Store access is not permitted.")

    search = request.GET.get("search", "").strip()

    items = StoreItem.objects.filter(
        store_type=store_type,
        is_active=True
    ).order_by("name")

    if search:
        items = items.filter(name__icontains=search)

    movements = StockMovement.objects.filter(
        item__store_type=store_type
    ).select_related("item", "recorded_by").order_by("-date")[:20]

    return render(request, "store_dashboard.html", {
        "store_type": store_type,
        "store_title": (
            "Normal Store" if store_type == "normal" else "Car Store"
        ),
        "items": items,
        "movements": movements,
        "search": search,
        "can_manage_store": role in ("admin", "supervisor"),
    })


@login_required
def add_store_item(request, store_type):
    from django.http import HttpResponseForbidden

    if get_user_role(request.user) not in ("admin", "supervisor"):
        return HttpResponseForbidden("Only Admin or Supervisor can add items.")

    if store_type not in ("normal", "car"):
        return redirect("/employee-dashboard/")

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        category = request.POST.get("category", "").strip()
        unit = request.POST.get("unit", "piece").strip() or "piece"

        try:
            quantity = Decimal(request.POST.get("quantity", "0"))
            threshold = Decimal(
                request.POST.get("low_stock_threshold", "5")
            )
            if quantity < 0 or threshold < 0:
                raise ValueError("Quantities cannot be negative.")
        except (InvalidOperation, ValueError):
            messages.error(request, "Enter valid non-negative quantities.")
            return redirect(f"/store/{store_type}/")

        if not name:
            messages.error(request, "Item name is required.")
            return redirect(f"/store/{store_type}/")

        StoreItem.objects.create(
            store_type=store_type,
            name=name,
            category=category,
            unit=unit,
            quantity=quantity,
            low_stock_threshold=threshold,
            description=request.POST.get("description", "").strip(),
        )

        messages.success(request, "Store item added.")
        return redirect(f"/store/{store_type}/")

    return redirect(f"/store/{store_type}/")


@login_required
def store_movement(request, store_type, item_id):
    from django.http import HttpResponseForbidden

    if get_user_role(request.user) not in ("admin", "supervisor"):
        return HttpResponseForbidden("Only Admin or Supervisor can change stock.")

    if store_type not in ("normal", "car"):
        return redirect("/employee-dashboard/")

    if request.method != "POST":
        return redirect(f"/store/{store_type}/")

    try:
        quantity = Decimal(request.POST.get("quantity", "0"))
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
    except (InvalidOperation, ValueError):
        messages.error(request, "Enter a valid quantity greater than zero.")
        return redirect(f"/store/{store_type}/")

    movement_type = request.POST.get("movement_type")
    if movement_type not in ("IN", "OUT"):
        messages.error(request, "Choose Stock Received or Stock Issued.")
        return redirect(f"/store/{store_type}/")

    reason = request.POST.get("reason", "").strip()

    try:
        with transaction.atomic():
            item = get_object_or_404(
                StoreItem.objects.select_for_update(),
                pk=item_id,
                store_type=store_type,
                is_active=True,
            )

            if movement_type == "OUT" and item.quantity < quantity:
                messages.error(
                    request,
                    f"Not enough stock. Available: {item.quantity} {item.unit}."
                )
                return redirect(f"/store/{store_type}/")

            if movement_type == "IN":
                item.quantity += quantity
            else:
                item.quantity -= quantity

            item.save(update_fields=["quantity", "updated_at"])

            StockMovement.objects.create(
                item=item,
                movement_type=movement_type,
                quantity=quantity,
                recorded_by=request.user,
                reason=reason,
                notes="",
            )

    except StoreItem.DoesNotExist:
        messages.error(request, "That store item was not found.")
        return redirect(f"/store/{store_type}/")

    messages.success(request, "Stock movement recorded successfully.")
    return redirect(f"/store/{store_type}/")
