from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.urls import reverse
import stripe

from product.models import Product
from .models import Orders, OrdersItem, Payment
from cart.cart import Cart

stripe.api_key = settings.STRIPE_SECRET_KEY

def fulfill_order(session):
    print("Fulfilling order for session:", session.id)
    try:
        order = Orders.objects.get(stripe_checkout_session_id=session.id)
        order.status = 'paid'
        order.save()

        payment = order.payment
        payment.status = 'success'
        payment.transaction_id = session.payment_intent
        payment.raw_response = session.to_dict()
        payment.save()

        print(f"Order {order.id} marked as paid and payment {payment.id} updated.")
    except Orders.DoesNotExist:
        print(f"Order with session ID {session.id} not found.")


@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")
    event = None

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        # Invalid payload
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return HttpResponse(status=400)

    # Handle the event
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        # Fulfill the purchase...
        fulfill_order(session)

    return HttpResponse(status=200)


def stripe_checkout(request):
    cart = Cart(request)
    if not cart:
        return redirect('cart_detail')

    order = Orders.objects.create(user=request.user if request.user.is_authenticated else None)
    if request.user.is_authenticated:
        order.first_name = request.user.first_name
        order.last_name = request.user.last_name
        order.email = request.user.email
    else:
        # For guest users, you might need to collect this information via a form
        order.first_name = "Guest"
        order.last_name = "User"
        order.email = "guest@example.com" # Placeholder
    order.address = "N/A"
    order.city = "N/A"
    order.postal_code = "N/A"
    order.country = "N/A"
    order.total_amount = cart.get_total_price()
    order.save()

    for item in cart:
        OrdersItem.objects.create(
            orders=order,
            product_name=item["product"].name,
            unit_price=item["price"],
            quantity=item["quantity"],
        )

    line_items = []
    for item in cart:
        line_items.append({
            'price_data': {
                'currency': settings.STRIPE_CURRENCY,
                'product_data': {
                    'name': item["product"].name,
                },
                'unit_amount': int(item["price"] * 100),
            },
            'quantity': item["quantity"],
        })

    if not line_items:
        return redirect('cart_detail')

    checkout_session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        line_items=line_items,
        mode='payment',
        success_url=request.build_absolute_uri(reverse('payment_success')) + '?session_id={CHECKOUT_SESSION_ID}',
        cancel_url=request.build_absolute_uri(reverse('payment_cancel')),
        metadata={
            'order_id': order.id
        }
    )

    order.stripe_checkout_session_id = checkout_session.id
    order.save()

    Payment.objects.create(
        orders=order,
        method='stripe',
        amount=order.total_amount,
        status='pending',
    )

    return redirect(checkout_session.url, code=303)

def payment_success(request):
    session_id = request.GET.get('session_id')
    if session_id:
        session = stripe.checkout.Session.retrieve(session_id)
        # The order fulfillment is now handled by the webhook
        # We just need to display a success message.
        return render(request, 'orders/payment_success.html', {'session': session})
    return redirect('product_list')

def payment_cancel(request):
    return render(request, 'orders/payment_cancel.html')
