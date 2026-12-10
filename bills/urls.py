from django.urls import path
from . import views

urlpatterns = [

    path('upload_bill/',views.upload_bill_page,name='upload_bill'),
    # path('upload_bill1/',views.uploadBill_page,name='upload_bill1'),
    path('my_bills/',views.my_bills,name='my_bills'),

]