from django.db import models
from django.conf import settings

# Create your models here.

class Bill(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    product_name = models.CharField(max_length=200)
    store_name = models.CharField(max_length=200,blank=True)
    purchase_date = models.DateField()
    amount = models.DecimalField(max_digits=10,decimal_places=2)
    bill_file = models.FileField(upload_to='bills/')
    warranty_file = models.FileField(upload_to='warranties/',blank=True,null=True)
    created_at = models.DateTimeField(auto_now_add=True)


def __str__(self):
    return self.product_name