from services.screening import rate_limit


def test_limit_applies_to_the_last_minute(monkeypatch):
    now = 0.0
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: now)
    limiter = rate_limit.RateLimiter(2)

    assert [limiter.allow() for _ in range(3)] == [True, True, False]
    now = 60.0
    assert limiter.allow()
