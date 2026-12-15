"""Gateway boundary. No card fields or card data belong in this application."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from typing import Protocol


class PaymentError(Exception):
    pass


@dataclass(frozen=True)
class PaymentRequest:
    amount_toman: int
    idempotency_key: str


@dataclass(frozen=True)
class PaymentReceipt:
    provider: str
    reference: str
    amount_toman: int


class PaymentGateway(Protocol):
    def pay(self, request: PaymentRequest) -> PaymentReceipt | PendingPayment:
        """Return a pending redirect or verified receipt or raise PaymentError. Must be idempotent."""
        ...


class MockGateway:
    def pay(self, request: PaymentRequest) -> PaymentReceipt | PendingPayment:
        if request.amount_toman < 0:
            raise PaymentError('Invalid amount')
        reference = 'MOCK-' + sha256(request.idempotency_key.encode()).hexdigest()[:24]
        return PaymentReceipt('mock', reference, request.amount_toman)


@dataclass(frozen=True)
class PendingPayment:
    authority: str
    amount_toman: int
    provider: str = 'zarinpal'

    @property
    def reference(self):
        return self.authority


class ZarinpalGateway:
    def __init__(self, merchant, public_url):
        from urllib.parse import urlsplit
        origin = urlsplit(public_url)
        if origin.scheme != 'https' or not origin.hostname or origin.hostname.endswith('.example.com'):
            raise ValueError('Set PUBLIC_URL to the public HTTPS shop origin')
        self.merchant = merchant
        self.callback = public_url.rstrip('/') + '/payment/return'

    def call(self, method, amount, **fields):
        import json
        from urllib.request import Request, urlopen
        payload = dict(merchant_id=self.merchant, amount=amount * 10, **fields)
        req = Request(f'https://api.zarinpal.com/pg/v4/payment/{method}.json',
                      json.dumps(payload).encode(), {'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=7) as response:
                data = json.load(response)['data']
                if isinstance(data, dict):
                    return data
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise PaymentError('Gateway unavailable') from exc
        raise PaymentError('Invalid gateway response')

    def pay(self, request):
        import re
        data = self.call('request', request.amount_toman, callback_url=self.callback,
                         description='Pooshe order ' + request.idempotency_key)
        authority = data.get('authority')
        if data.get('code') != 100 or not isinstance(authority, str) or not re.fullmatch('[A-Za-z0-9]{36}', authority):
            raise PaymentError('Request failed')
        return PendingPayment(authority, request.amount_toman)

    def verify(self, amount, authority):
        data = self.call('verify', amount, authority=authority)
        if data.get('code') not in (100, 101) or not data.get('ref_id'):
            raise PaymentError('Verification failed')
        return PaymentReceipt('zarinpal', str(data['ref_id']), amount)
