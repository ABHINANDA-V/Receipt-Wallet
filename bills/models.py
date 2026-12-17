
from django.db import models
from django.conf import settings


class Bill(models.Model):

    CATEGORY_CHOICES = [
        ('electronics', 'Electronics'),
        ('home_appliances', 'Home Appliances'),
        ('mobile', 'Mobile'),
        ('fashion', 'Fashion'),
        ('grocery', 'Grocery'),
        ('other', 'Other'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    product_name = models.CharField(max_length=200)

    invoice_number = models.CharField(
        max_length=100,
        blank=True,
        default=''
    )

    store_name = models.CharField(
        max_length=200,
        blank=True,
        default=''
    )

    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default='other'
    )

    purchase_date = models.DateField()

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    bill_file = models.FileField(upload_to='bills/')

    warranty_file = models.FileField(
        upload_to='warranties/',
        blank=True,
        null=True
    )

    warranty_expiry_date = models.DateField(
        blank=True,
        null=True
    )

    # Warranty Email Reminder Status

    seven_day_reminder_sent = models.BooleanField(default=False)

    expiry_day_reminder_sent = models.BooleanField(default=False)

    ocr_text = models.TextField(blank=True)

    is_confirmed = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.product_name


class ActivityLog(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    bill = models.ForeignKey(
        Bill,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(max_length=100)

    description = models.CharField(max_length=255)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.description
