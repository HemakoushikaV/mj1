from django.urls import path
from . import views

urlpatterns = [
    path("create-checkout-session/", views.stripe_checkout, name="stripe_checkout"),
    path("payment-success/", views.payment_success, name="payment_success"),
    path("payment-cancel/", views.payment_cancel, name="payment_cancel"),
    path("webhook/", views.stripe_webhook, name="stripe_webhook"),
]