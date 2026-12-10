
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Bill


@login_required(login_url='login')
def upload_bill_page(request):

    if request.method == 'POST':

        product_name = request.POST.get('product_name')
        store_name = request.POST.get('store_name')
        purchase_date = request.POST.get('purchase_date')
        amount = request.POST.get('amount')

        bill_file = request.FILES.get('bill_file')
        warranty_file = request.FILES.get('warranty_file')

        if product_name and purchase_date and amount and bill_file:

            Bill.objects.create(
                user=request.user,
                product_name=product_name,
                store_name=store_name,
                purchase_date=purchase_date,
                amount=amount,
                bill_file=bill_file,
                warranty_file=warranty_file
            )

            messages.success(
                request,
                'Bill uploaded successfully!'
            )

            return redirect('upload_bill')

        else:
            messages.error(
                request,
                'Please fill all required fields and select a bill.'
            )

    return render(
        request,
        'upload_bill.html'
    )


# def uploadBill_page(request):
#     return render(request,'upload_bill1.html')


# def my_bills(request):
#     return render(request,'my_bills.html')



@login_required(login_url='login')
def my_bills(request):

    bills = Bill.objects.filter(user=request.user).order_by('-created_at')

    return render(request, 'my_bills.html', {
        'bills': bills
    })

