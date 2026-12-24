"""
Redis fixed-window rate limiter.

One round trip evaluates an ordered list of rules atomically (Lua). Evaluation
stops at the first violated rule, so later counters are not consumed by a
request that was already rejected. The TTL is set when a counter is created and
never extended, therefore hammering a limit cannot prolong the block.
"""

import logging
import math
from collections.abc import Sequence
from dataclasses import dataclass

from django.conf import settings
from django.utils.crypto import salted_hmac
from django_redis import get_redis_connection
from redis.exceptions import RedisError

from .rate_limit import RateLimit

logger = logging.getLogger()

# KEYS[i]  -> counter key of rule i
# ARGV     -> limit_1, window_ms_1, limit_2, window_ms_2, ...
# Returns {violated_rule_index (1-based, 0 = all allowed), ttl_ms}.
_HIT_SCRIPT = """
for i = 1, #KEYS do
    local limit = tonumber(ARGV[(i - 1) * 2 + 1])
    local window = tonumber(ARGV[(i - 1) * 2 + 2])
    local count = redis.call('INCR', KEYS[i])
    local ttl = redis.call('PTTL', KEYS[i])
    if ttl < 0 then
        redis.call('PEXPIRE', KEYS[i], window)
        ttl = window
    end
    if count > limit then
        return {i, ttl}
    end
end
return {0, 0}
"""


@dataclass(frozen=True, slots=True)
class RateLimitRule:
    scope: str        # e.g. "account.otp.send.phone.hour"
    identifier: str   # e.g. client IP or hash_identifier(phone)
    rate: RateLimit


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    allowed: bool
    retry_after: int = 0                  # seconds, 0 when allowed
    rule: RateLimitRule | None = None     # the violated rule, if any


ALLOWED = RateLimitResult(allowed=True)


def get_connection():
    """Raw redis-py client bound to the cache alias used for security state."""
    return get_redis_connection(getattr(settings, "RATE_LIMIT_CACHE_ALIAS", "default"))


def make_key(*parts: str) -> str:
    """Namespaced Redis key. Raw connections bypass Django's KEY_PREFIX."""
    return ":".join((getattr(settings, "REDIS_KEY_PREFIX", "prime"), *parts))


def hash_identifier(value: str) -> str:
    """Keyed hash so phone numbers never appear in Redis keys or key dumps."""
    return salted_hmac("core.ratelimit.identifier", value, algorithm="sha256").hexdigest()[:32]


def hit(rules: Sequence[RateLimitRule], *, fail_open: bool = True) -> RateLimitResult:
    """
    Count one hit against every rule (in order) and report the first violation.

    ``fail_open=True`` lets traffic through when Redis is down (availability);
    use ``False`` where a missing limiter is itself dangerous (sending SMS).
    """
    if not rules:
        return ALLOWED

    keys = [make_key("rl", rule.scope, rule.identifier) for rule in rules]
    args: list[int] = []
    for rule in rules:
        args += [rule.rate.limit, rule.rate.window * 1000]

    try:
        script = get_connection().register_script(_HIT_SCRIPT)
        index, ttl_ms = script(keys=keys, args=args)
    except RedisError:
        logger.exception("Rate limiter backend unavailable")
        if fail_open:
            return ALLOWED
        raise

    if index == 0:
        return ALLOWED
    return RateLimitResult(
        allowed=False,
        retry_after=max(1, math.ceil(ttl_ms / 1000)),
        rule=rules[index - 1],
    )
