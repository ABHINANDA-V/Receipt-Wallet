
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta

from bills.models import Bill


def home(request):
    return render(request,'home.html')

@login_required(login_url='login')
def dashboard_page(request):

    today = timezone.localdate()
    next_month = today + timedelta(days=30)

    bills = Bill.objects.filter(
        user=request.user,
        is_confirmed=True
    )

    total_bills = bills.count()

    total_products = bills.values(
        'product_name'
    ).distinct().count()

    active_warranties = bills.filter(
        warranty_expiry_date__gte=today
    ).count()

    expiring_soon = bills.filter(
        warranty_expiry_date__gte=today,
        warranty_expiry_date__lte=next_month
    ).count()

    recent_bills = bills.order_by(
        '-created_at'
    )[:5]

    upcoming_warranties = bills.filter(
        warranty_expiry_date__gte=today
    ).order_by('warranty_expiry_date')[:5]

    return render(
        request,
        'dashboard.html',
        {
            'total_bills': total_bills,
            'total_products': total_products,
            'active_warranties': active_warranties,
            'expiring_soon': expiring_soon,
            'recent_bills': recent_bills,
            'upcoming_warranties': upcoming_warranties,
        }
    )
