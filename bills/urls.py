
from django.urls import path
from . import views

urlpatterns = [

    # Upload and OCR
    path(
        'upload_bill/',
        views.upload_bill_page,
        name='upload_bill'
    ),

    path(
        'ocr-review/<int:pk>/',
        views.ocr_review,
        name='ocr_review'
    ),

    # Bills
    path(
        'my_bills/',
        views.my_bills,
        name='my_bills'
    ),

    path(
        'bill-details/<int:pk>/',
        views.bill_details,
        name='bill_details'
    ),

    path(
        'search-bills/',
        views.search_bills,
        name='search_bills'
    ),

    # Warranty
    path(
        'warranty_tracker/',
        views.warranty_tracker,
        name='warranty_tracker'
    ),

    # Settings and History
    path(
        'settings/',
        views.settings_page,
        name='settings'
    ),

    path(
        'recent-history/',
        views.recent_history,
        name='recent_history'
    ),

    # Download Bill
    path(
    'download-bill/<int:pk>/',
    views.download_bill,
    name='download_bill'
    ),

    # Download Warranty
    path(
    'download-warranty/<int:pk>/',
    views.download_warranty,
    name='download_warranty'
    ),

    # Edit Bill
    path(
    'edit-bill/<int:pk>/',
    views.edit_bill,
    name='edit_bill'
    ),

    # Delete Bill
    path(
    'delete-bill/<int:pk>/',
    views.delete_bill,
    name='delete_bill'
    ),

]
