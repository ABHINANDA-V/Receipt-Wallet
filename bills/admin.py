from django.contrib import admin
from .models import Bill


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):

    list_display = (
        'product_name',
        'store_name',
        'purchase_date',
        'amount',
        'user',
    )

    search_fields = (
        'product_name',
        'store_name',
    )

    list_filter = (
        'purchase_date',
    )