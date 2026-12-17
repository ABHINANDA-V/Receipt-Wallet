
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone

from bills.models import Bill


class Command(BaseCommand):
    help = "Send automatic warranty expiry reminder emails."

    def handle(self, *args, **options):

        today = timezone.localdate()
        seven_days_later = today + timedelta(days=7)

        sent_count = 0
        failed_count = 0

        # Find confirmed bills with warranty expiry dates
        bills = Bill.objects.filter(
            is_confirmed=True,
            warranty_expiry_date__in=[today, seven_days_later]
        ).select_related("user")

        for bill in bills:

            recipient_email = (bill.user.email or "").strip()

            # Skip bills if the owner has no email address
            if not recipient_email:
                self.stdout.write(
                    self.style.WARNING(
                        f"Skipped: {bill.product_name} - No email address."
                    )
                )
                continue

            # Check whether the reminder should be sent
            if bill.warranty_expiry_date == seven_days_later:

                if bill.seven_day_reminder_sent:
                    continue

                subject = "Receipt Wallet - Warranty Expiring in 7 Days"

                message = f"""
Hello {bill.user.first_name or bill.user.username},

This is a reminder from Receipt Wallet.

Your product warranty will expire in 7 days.

Product Name: {bill.product_name}
Store Name: {bill.store_name or 'Not provided'}
Warranty Expiry Date: {bill.warranty_expiry_date.strftime('%d-%m-%Y')}

Please make sure to use your warranty before it expires.

Thank you for using Receipt Wallet.

Regards,
Receipt Wallet Team
"""

                reminder_field = "seven_day_reminder_sent"

            elif bill.warranty_expiry_date == today:

                if bill.expiry_day_reminder_sent:
                    continue

                subject = "Receipt Wallet - Warranty Expires Today"

                message = f"""
Hello {bill.user.first_name or bill.user.username},

This is a reminder from Receipt Wallet.

Your product warranty expires today.

Product Name: {bill.product_name}
Store Name: {bill.store_name or 'Not provided'}
Warranty Expiry Date: {bill.warranty_expiry_date.strftime('%d-%m-%Y')}

Today is the last day of your product warranty.

Thank you for using Receipt Wallet.

Regards,
Receipt Wallet Team
"""

                reminder_field = "expiry_day_reminder_sent"

            else:
                continue

            try:
                send_mail(
                    subject,
                    message,
                    None,
                    [recipient_email],
                    fail_silently=False,
                )

                # Mark the reminder as sent only after successful sending
                setattr(bill, reminder_field, True)
                bill.save(update_fields=[reminder_field])

                sent_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Email sent to {recipient_email} for {bill.product_name}"
                    )
                )

            except Exception as error:

                failed_count += 1

                self.stdout.write(
                    self.style.ERROR(
                        f"Failed for {bill.product_name}: {error}"
                    )
                )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(f"Total emails sent: {sent_count}")
        )
        self.stdout.write(
            self.style.WARNING(f"Failed emails: {failed_count}")
        )
        self.stdout.write("Warranty reminder process completed.")
