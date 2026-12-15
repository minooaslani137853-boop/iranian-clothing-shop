from time import time
from flask import current_app


def public_offer():
    config = current_app.config
    deadline = config.get('PUBLIC_OFFER_UNTIL', 0)
    if config.get('DISCOUNT_CODE') and deadline > time():
        return deadline
