# import stripe
# from django.conf import settings

# stripe.api_key = settings.STRIPE_SECRET_KEY

# def create_stripe_payment(amount, metadata):
#     intent = stripe.PaymentIntent.create(
#         amount=int(amount * 100),
#         currency="inr",
#         metadata=metadata,
#         automatic_payment_methods={"enabled": True}
#     )
#     return intent.client_secret, intent.id
