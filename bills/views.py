
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.dateparse import parse_date
from datetime import date, timedelta,datetime
from decimal import Decimal, InvalidOperation
import os
from django.http import FileResponse, Http404
import pymupdf as fitz
from django.contrib.auth.models import User
from django.db.models import Q, Sum, Count
from django.utils import timezone
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from .models import Bill, ActivityLog

from datetime import timedelta
from django.core.mail import send_mail
from django.utils import timezone

import re
# ================= OCR FUNCTION =================
def read_bill_text(file_path):

    document = fitz.open(file_path)

    extracted_text = []

    try:

        for page in document:

            text = page.get_text("text")

            if len(text.strip()) < 30:

                text_page = page.get_textpage_ocr(
                    language="eng",
                    dpi=250,
                    full=True,
                    tessdata=r"C:\Program Files\Tesseract-OCR\tessdata"
                )

                text = page.get_text(
                    "text",
                    textpage=text_page
                )

            extracted_text.append(text)

    finally:

        document.close()

    return "\n".join(extracted_text)


def extract_bill_details(text):

    data = {
        'invoice_number': '',
        'store_name': '',
        'product_name': '',
        'purchase_date': None,
        'amount': None,
    }

    if not text:
        return data

    # Invoice Number

    invoice_match = re.search(
        r'(?:invoice\s*(?:no|number)|bill\s*no|inv\s*no)'
        r'\s*[:#-]?\s*([A-Z0-9/-]+)',
        text,
        re.IGNORECASE
    )

    if invoice_match:
        data['invoice_number'] = invoice_match.group(1)

    # Purchase Date

    date_match = re.search(
        r'(?:purchase\s*date|invoice\s*date|bill\s*date|date)'
        r'\s*[:\-]?\s*'
        r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})',
        text,
        re.IGNORECASE
    )

    if date_match:

        date_text = date_match.group(1)

        for fmt in (
            '%d/%m/%Y',
            '%d-%m-%Y',
            '%d/%m/%y',
            '%d-%m-%y',
            '%m/%d/%Y',
            '%m-%d-%Y'
        ):

            try:

                data['purchase_date'] = datetime.strptime(
                    date_text,
                    fmt
                ).date()

                break

            except ValueError:
                continue

    # Total Amount

    amount_match = re.search(
        r'(?:grand\s*total|net\s*amount|total\s*amount|'
        r'amount\s*payable|invoice\s*total|total)'
        r'\s*[:\-]?\s*(?:INR|Rs\.?|₹)?\s*'
        r'([\d,]+\.?\d{0,2})',
        text,
        re.IGNORECASE
    )

    if amount_match:

        try:

            from decimal import Decimal

            value = Decimal(
                amount_match.group(1).replace(',', '')
            )

            if value.is_finite() and value > 0:
                data['amount'] = value

        except Exception:
            pass

    # Product Name

    product_match = re.search(
        r'(?:product\s*name|item\s*name)'
        r'\s*[:\-]\s*([^\n]+)',
        text,
        re.IGNORECASE
    )

    if product_match:

        data['product_name'] = (
            product_match.group(1).strip()
        )

    # Store Name

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if lines:

        data['store_name'] = lines[0][:200]

    return data


# ================= BILL UPLOAD =================


@login_required(login_url='login')
def upload_bill_page(request):

    if request.method == 'POST':

        bill_file = request.FILES.get('bill_file')
        warranty_file = request.FILES.get('warranty_file')

        product_name = request.POST.get(
            'product_name', ''
        ).strip()

        store_name = request.POST.get(
            'store_name', ''
        ).strip()

        purchase_date = request.POST.get('purchase_date')
        amount = request.POST.get('amount')

        warranty_expiry_date = request.POST.get(
            'warranty_expiry_date'
        )
        category = request.POST.get('category', 'other')

        if not bill_file or not product_name or not purchase_date or not amount:

            messages.error(request, 'Please fill all required fields.')
            return redirect('upload_bill')

        try:

            bill = Bill.objects.create(
                user=request.user,
                product_name=product_name,
                store_name=store_name,
                purchase_date=purchase_date,
                amount=Decimal(amount),
                bill_file=bill_file,
                warranty_file=warranty_file,
                warranty_expiry_date=(
                    parse_date(warranty_expiry_date)
                    if warranty_expiry_date else None
                ),
                is_confirmed=False,
                category=category,
            )

            try:

                text = read_bill_text(bill.bill_file.path)

                details = extract_bill_details(text)

                bill.ocr_text = text

                if details['invoice_number']:
                    bill.invoice_number = details['invoice_number']

                if details['store_name']:
                    bill.store_name = details['store_name']

                if details['product_name']:
                    bill.product_name = details['product_name']

                if details['purchase_date']:
                    bill.purchase_date = details['purchase_date']

                if details['amount']:
                    bill.amount = details['amount']

                bill.save()

            except Exception as error:

                print('OCR ERROR:', error)

                messages.warning(
                    request,
                    'Bill uploaded, but OCR failed. Please verify the details manually.'
                )

            return redirect('ocr_review', pk=bill.pk)

        except (ValueError, InvalidOperation):

            messages.error(request, 'Please enter a valid amount.')

    return render(request, 'upload_bill.html')


# ================= OCR REVIEW =================

@login_required(login_url='login')
def ocr_review(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        product_name = request.POST.get(
            'product_name', ''
        ).strip()

        invoice_number = request.POST.get(
            'invoice_number', ''
        ).strip()

        store_name = request.POST.get(
            'store_name', ''
        ).strip()

        category = request.POST.get('category', 'other')

        purchase_date = parse_date(
            request.POST.get('purchase_date', '')
        )

        warranty_expiry_date = parse_date(
            request.POST.get('warranty_expiry_date', '')
        )

        try:

            amount = Decimal(
                request.POST.get('amount', '')
            )

            if not amount.is_finite() or amount <= 0:
                raise ValueError

        except (ValueError, InvalidOperation):

            messages.error(request, 'Enter a valid amount.')
            return redirect('ocr_review', pk=bill.pk)

        if (
            not product_name
            or not purchase_date
            or category not in dict(Bill.CATEGORY_CHOICES)
        ):

            messages.error(
                request,
                'Please complete all required details.'
            )

            return redirect('ocr_review', pk=bill.pk)

        if (
            warranty_expiry_date
            and warranty_expiry_date < purchase_date
        ):

            messages.error(
                request,
                'Warranty expiry cannot be before purchase date.'
            )

            return redirect('ocr_review', pk=bill.pk)

        bill.product_name = product_name
        bill.invoice_number = invoice_number
        bill.store_name = store_name
        bill.category = category
        bill.purchase_date = purchase_date
        bill.amount = amount
        bill.warranty_expiry_date = warranty_expiry_date
        bill.is_confirmed = True

        bill.save()

                # Send immediate warranty email for upcoming expiry
        today = timezone.localdate()

        if (
            bill.warranty_expiry_date
            and today <= bill.warranty_expiry_date <= today + timedelta(days=7)
        ):

            recipient_email = (request.user.email or '').strip()

            if recipient_email:

                days_left = (bill.warranty_expiry_date - today).days

                if days_left == 0:
                    subject = 'Receipt Wallet - Warranty Expires Today'
                    reminder_message = 'Your product warranty expires today.'

                else:
                    subject = 'Receipt Wallet - Upcoming Warranty Expiry'
                    reminder_message = (
                        f'Your product warranty will expire in {days_left} day(s).'
                    )

                email_message = f"""
Hello {request.user.first_name or request.user.username},

{reminder_message}

Product Name: {bill.product_name}
Store Name: {bill.store_name or 'Not provided'}
Warranty Expiry Date: {bill.warranty_expiry_date.strftime('%d-%m-%Y')}

Please make sure to use your warranty before it expires.

Regards,
Receipt Wallet Team
"""

                try:
                    send_mail(
                        subject,
                        email_message,
                        None,
                        [recipient_email],
                        fail_silently=False,
                    )

                    if days_left == 0:
                        bill.expiry_day_reminder_sent = True

                    elif days_left == 7:
                        bill.seven_day_reminder_sent = True

                    if days_left in [0, 7]:
                        bill.save(update_fields=[
                            'expiry_day_reminder_sent',
                            'seven_day_reminder_sent'
                        ])

                    messages.success(
                        request,
                        'Warranty email notification sent successfully!'
                    )

                except Exception as error:
                    print('WARRANTY EMAIL ERROR:', error)

                    messages.warning(
                        request,
                        'Bill confirmed, but warranty email could not be sent.'
                    )

            else:
                messages.warning(
                    request,
                    'Bill confirmed, but your account has no email address.'
                )

        ActivityLog.objects.create(
            user=request.user,
            bill=bill,
            action='Bill Uploaded',
            description=f'{bill.product_name} bill confirmed'
        )

        messages.success(
            request,
            'Bill details confirmed successfully!'
        )

        return redirect('bill_details', pk=bill.pk)

    return render(
        request,
        'ocr_review.html',
        {
            'bill': bill,
            'categories': Bill.CATEGORY_CHOICES
        }
    )

# ================= MY BILLS =================

@login_required(login_url='login')
def my_bills(request):

    bills = Bill.objects.filter(
        user=request.user,
        is_confirmed=True
    ).order_by('-created_at')

    return render(
        request,
        'my_bills.html',
        {'bills': bills}
    )


# ================= WARRANTY TRACKER =================


@login_required(login_url='login')
def warranty_tracker(request):

    today = timezone.localdate()
    next_month = today + timedelta(days=30)

    warranties = Bill.objects.filter(
        user=request.user,
        is_confirmed=True,
        warranty_expiry_date__isnull=False
    ).order_by('warranty_expiry_date')

    active_count = warranties.filter(
        warranty_expiry_date__gte=today
    ).count()

    expiring_count = warranties.filter(
        warranty_expiry_date__gte=today,
        warranty_expiry_date__lte=next_month
    ).count()

    expired_count = warranties.filter(
        warranty_expiry_date__lt=today
    ).count()

    for bill in warranties:

        bill.days_left = (
            bill.warranty_expiry_date - today
        ).days

    return render(
        request,
        'warranty_tracker.html',
        {
            'warranties': warranties,
            'active_count': active_count,
            'expiring_count': expiring_count,
            'expired_count': expired_count,
        }
    )






@login_required(login_url='login')
def bill_details(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
        user=request.user,
        is_confirmed=True
    )

    warranty_years = None

    if bill.warranty_expiry_date:

        warranty_years = (
            bill.warranty_expiry_date.year
            - bill.purchase_date.year
        )

    return render(
        request,
        'bill_details.html',
        {
            'bill': bill,
            'warranty_years': warranty_years
        }
    )


# ================= DOWNLOAD BILL =================

@login_required(login_url='login')
def download_bill(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
        user=request.user
    )

    if not bill.bill_file:
        raise Http404("Bill file not found")

    return FileResponse(
        bill.bill_file.open('rb'),
        as_attachment=True,
        filename=os.path.basename(bill.bill_file.name)
    )


# ================= DOWNLOAD WARRANTY =================

@login_required(login_url='login')
def download_warranty(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
        user=request.user
    )

    if not bill.warranty_file:
        raise Http404("Warranty file not found")

    return FileResponse(
        bill.warranty_file.open('rb'),
        as_attachment=True,
        filename=os.path.basename(bill.warranty_file.name)
    )




@login_required(login_url='login')
def search_bills(request):

    bills = Bill.objects.filter(
        user=request.user,
        is_confirmed=True
    )

    keyword = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    start_date = request.GET.get('start_date', '')
    end_date = request.GET.get('end_date', '')

    if keyword:

        bills = bills.filter(
            Q(product_name__icontains=keyword) |
            Q(store_name__icontains=keyword) |
            Q(invoice_number__icontains=keyword)
        )

    if category in dict(Bill.CATEGORY_CHOICES):

        bills = bills.filter(category=category)

    if start_date:

        parsed_start = parse_date(start_date)

        if parsed_start:
            bills = bills.filter(
                purchase_date__gte=parsed_start
            )

    if end_date:

        parsed_end = parse_date(end_date)

        if parsed_end:
            bills = bills.filter(
                purchase_date__lte=parsed_end
            )

    return render(
        request,
        'search_bills.html',
        {
            'bills': bills.order_by('-purchase_date'),
            'categories': Bill.CATEGORY_CHOICES,
            'keyword': keyword,
            'selected_category': category,
            'start_date': start_date,
            'end_date': end_date
        }
    )




@login_required(login_url='login')
def settings_page(request):

    user = request.user

    password_form = PasswordChangeForm(user)

    if request.method == 'POST':

        action = request.POST.get('action')

        if action == 'profile':

            full_name = request.POST.get(
                'first_name', ''
            ).strip()

            email = request.POST.get(
                'email', ''
            ).strip()

            if not full_name or not email:

                messages.error(
                    request,
                    'Please enter your name and email.'
                )

            elif (
                User.objects.filter(username=email)
                .exclude(pk=user.pk)
                .exists()
            ):

                messages.error(
                    request,
                    'This email is already registered.'
                )

            else:

                user.first_name = full_name
                user.email = email
                user.username = email
                user.save()

                ActivityLog.objects.create(
                    user=user,
                    action='Profile Updated',
                    description='Profile information updated'
                )

                messages.success(
                    request,
                    'Profile updated successfully!'
                )

                return redirect('settings')

        elif action == 'password':

            password_form = PasswordChangeForm(
                user,
                request.POST
            )

            if password_form.is_valid():

                user = password_form.save()

                update_session_auth_hash(
                    request,
                    user
                )

                ActivityLog.objects.create(
                    user=user,
                    action='Password Changed',
                    description='Account password changed'
                )

                messages.success(
                    request,
                    'Password changed successfully!'
                )

                return redirect('settings')

            else:

                messages.error(
                    request,
                    'Please correct the password errors.'

                )

    return render(
        request,
        'settings.html',
        {
            'password_form': password_form
        }
    )


@login_required(login_url='login')
def recent_history(request):

    activities = ActivityLog.objects.filter(
        user=request.user
    ).select_related('bill')[:100]

    return render(
        request,
        'recent_history.html',
        {
            'activities': activities
        }
    )



# ================= EDIT BILL =================

@login_required(login_url='login')
def edit_bill(request, pk):

    bill = get_object_or_404(
        Bill,
        pk=pk,
        user=request.user
    )

    if request.method == 'POST':

        product_name = request.POST.get('product_name', '').strip()
        invoice_number = request.POST.get('invoice_number', '').strip()
        store_name = request.POST.get('store_name', '').strip()
        category = request.POST.get('category')
        purchase_date = parse_date(request.POST.get('purchase_date', ''))
        warranty_expiry_date = parse_date(
            request.POST.get('warranty_expiry_date', '')
        )

        try:
            amount = Decimal(request.POST.get('amount', ''))
        except (InvalidOperation, TypeError):
            amount = None

        # Validate required fields
        if not product_name or not purchase_date or amount is None or amount <= 0:
            messages.error(request, 'Please enter valid bill details.')
            return redirect('edit_bill', pk=bill.pk)

        if category not in dict(Bill.CATEGORY_CHOICES):
            messages.error(request, 'Please select a valid category.')
            return redirect('edit_bill', pk=bill.pk)

        if request.POST.get('warranty_expiry_date') and not warranty_expiry_date:
            messages.error(request, 'Please enter a valid warranty expiry date.')
            return redirect('edit_bill', pk=bill.pk)

        # Reset reminder status if warranty expiry date changes
        if bill.warranty_expiry_date != warranty_expiry_date:
            bill.seven_day_reminder_sent = False
            bill.expiry_day_reminder_sent = False

        # Update bill details
        bill.product_name = product_name
        bill.invoice_number = invoice_number
        bill.store_name = store_name
        bill.category = category
        bill.purchase_date = purchase_date
        bill.amount = amount
        bill.warranty_expiry_date = warranty_expiry_date

        # Replace bill file only if a new file is selected
        if request.FILES.get('bill_file'):
            bill.bill_file = request.FILES['bill_file']

        # Replace warranty file only if a new file is selected
        if request.FILES.get('warranty_file'):
            bill.warranty_file = request.FILES['warranty_file']

        bill.save()

        messages.success(request, 'Bill updated successfully!')

        return redirect('my_bills')

    return render(request, 'edit_bill.html', {
        'bill': bill
    })

# ================= DELETE BILL =================

@login_required(login_url='login')
def delete_bill(request, pk):

    if request.method == 'POST':

        bill = get_object_or_404(
            Bill,
            pk=pk,
            user=request.user
        )

        # Delete uploaded files from storage
        if bill.bill_file:
            bill.bill_file.delete(save=False)

        if bill.warranty_file:
            bill.warranty_file.delete(save=False)

        bill.delete()

        messages.success(request, 'Bill deleted successfully!')
        if request.POST.get('next') == 'warranty_tracker':
            return redirect('warranty_tracker')

        return redirect('my_bills')
