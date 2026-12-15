from collections import deque
from threading import Lock
from time import monotonic
from flask import abort, current_app, request

lock = Lock()


def limit(scope, count, seconds=60):
    key = (scope, request.remote_addr)
    now = monotonic()
    with lock:
        buckets = current_app.extensions.setdefault('limits', {})
        if len(buckets) > 4096:
            for old in list(buckets):
                if buckets[old][-1] < now - 900:
                    del buckets[old]
        hits = buckets.setdefault(key, deque())
        while hits and hits[0] <= now - seconds:
            hits.popleft()
        if len(hits) >= count:
            abort(429)
        hits.append(now)
