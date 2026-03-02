from django.conf import settings
from django.db import models
from django.utils import timezone




class Orders(models.Model):
    stripe_checkout_session_id = models.CharField(max_length=255, blank=True, null=True)
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("shipped", "Shipped"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        null=True,
        blank=True,
    )
    
    email = models.EmailField(blank=True, null=True)

    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )

    
    total_amount = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )

    def __str__(self):
        return f"Orders #{self.id} - {self.first_name} {self.last_name}"

    def get_total_amount(self):
        return sum(item.get_total_price() for item in self.items.all())


class OrdersItem(models.Model):
    orders = models.ForeignKey(
        Orders,
        on_delete=models.CASCADE,
        related_name="items"
    )
    
    product_name = models.CharField(max_length=255)  
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.product_name} (x{self.quantity})"

    def get_total_price(self):
        return self.unit_price * self.quantity


class Payment(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ("card", "Card"),
        ("cod", "Cash on Delivery"),
        ("paypal", "PayPal"),
        ("stripe", "Stripe"),
        ("razorpay", "Razorpay"),
        ("other", "Other"),
    ]

    PAYMENT_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    orders = models.OneToOneField(
        Orders,
        on_delete=models.CASCADE,
        related_name="payment"
    )
    method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default="card",
    )
    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default="pending",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="ID from payment gateway"
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    raw_response = models.JSONField(
        blank=True,
        null=True,
        help_text="Full gateway response (optional)"
    )

    def __str__(self):
        return self.id