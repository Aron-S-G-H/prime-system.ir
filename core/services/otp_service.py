import re
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass
from django.utils.crypto import constant_time_compare, salted_hmac
from redis.exceptions import RedisError
from core.ratelimit import RateLimit, RateLimitRule, get_connection, hash_identifier, hit, make_key
from core.services.sms import send_otp_sms
from django.conf import settings
from core.exceptions import (
    OtpAttemptsExceeded,
    OtpChallengeExpired,
    OtpDeliveryFailed,
    OtpInvalidCode,
    OtpRateLimited,
    OtpResendLimitReached,
    OtpUnavailable,
)

_CHALLENGE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}\Z")  # token_urlsafe(32)

# KEYS[1] challenge | ARGV: max_attempts
# -> {0} missing/expired | {-1} attempts exhausted (key deleted) | {1, mac, phone, attempts}
_VERIFY_SCRIPT = """
local data = redis.call('HMGET', KEYS[1], 'mac', 'phone')
if not data[1] then
    return {0}
end
local attempts = redis.call('HINCRBY', KEYS[1], 'attempts', 1)
if attempts > tonumber(ARGV[1]) then
    redis.call('DEL', KEYS[1])
    return {-1}
end
return {1, data[1], data[2], attempts}
"""

# KEYS[1] challenge | ARGV: new_mac, now, cooldown, max_resends, ttl_ms
# -> {-1, 0} expired | {-2, wait_seconds} cooling down | {-3, 0} resend cap | {1, 0} ok
_RESEND_SCRIPT = """
if redis.call('EXISTS', KEYS[1]) == 0 then
    return {-1, 0}
end
local sent_at = tonumber(redis.call('HGET', KEYS[1], 'sent_at'))
local wait = sent_at + tonumber(ARGV[3]) - tonumber(ARGV[2])
if wait > 0 then
    return {-2, wait}
end
if tonumber(redis.call('HGET', KEYS[1], 'resends')) >= tonumber(ARGV[4]) then
    return {-3, 0}
end
redis.call('HSET', KEYS[1], 'mac', ARGV[1], 'sent_at', ARGV[2])
redis.call('HINCRBY', KEYS[1], 'resends', 1)
redis.call('PEXPIRE', KEYS[1], tonumber(ARGV[5]))
return {1, 0}
"""


@dataclass(frozen=True, slots=True)
class OtpChallenge:
    id: str
    expires_in: int     # seconds the code stays valid
    resend_after: int   # seconds until a resend is allowed


def mask_phone(phone: str) -> str:
    return f"{phone[:4]}***{phone[-4:]}" if len(phone) >= 8 else "***"


@contextmanager
def _redis_guard():
    try:
        yield
    except RedisError as exc:
        # logger.exception("OTP store unavailable")
        raise OtpUnavailable from exc


class OtpService:
    def __init__(self) -> None:
        self._send_ip = RateLimit.parse(settings.OTP_SEND_IP)
        self._send_phone_hour = RateLimit.parse(settings.OTP_SEND_PHONE_HOUR)
        self._send_phone_day = RateLimit.parse(settings.OTP_SEND_PHONE_DAY)
        self._send_global = RateLimit.parse(settings.OTP_SEND_GLOBAL)
        self._verify_ip = RateLimit.parse(settings.OTP_VERIFY_IP)
        self._phone_cooldown = RateLimit(1, settings.OTP_RESEND_COOLDOWN)

    def request_code(self, *, phone: str, ip: str) -> OtpChallenge:
        with _redis_guard():
            self._enforce_send_limits(phone=phone, ip=ip)
            challenge_id = secrets.token_urlsafe(32)
            code = self._generate_code()
            key = self._key(challenge_id)
            connection = get_connection()
            with connection.pipeline(transaction=True) as pipe:
                pipe.hset(
                    key,
                    mapping={
                        "phone": phone,
                        "mac": self._mac(challenge_id, phone, code),
                        "attempts": 0,
                        "resends": 0,
                        "sent_at": int(time.time()),
                    },
                )
                pipe.pexpire(key, settings.OTP_TTL * 1000)
                pipe.execute()
            try:
                self._deliver(phone, code)
            except OtpDeliveryFailed:
                connection.delete(key)
                raise
        # logger.info("OTP requested phone=%s ip=%s", mask_phone(phone), ip)
        return OtpChallenge(challenge_id, settings.OTP_TTL, settings.OTP_RESEND_COOLDOWN)

    def resend_code(self, *, challenge_id: str, ip: str) -> OtpChallenge:
        """Replace the code of a live challenge and send it again."""
        key = self._key_or_expired(challenge_id)
        with _redis_guard():
            connection = get_connection()
            raw_phone = connection.hget(key, "phone")
            if raw_phone is None:
                raise OtpChallengeExpired
            phone = raw_phone.decode()

            self._enforce_send_limits(phone=phone, ip=ip)

            code = self._generate_code()
            script = connection.register_script(_RESEND_SCRIPT)
            status, wait = script(
                keys=[key],
                args=[
                    self._mac(challenge_id, phone, code),
                    int(time.time()),
                    settings.OTP_RESEND_COOLDOWN,
                    settings.OTP_MAX_RESEND,
                    settings.OTP_TTL * 1000,
                ],
            )
            if status == -1:
                raise OtpChallengeExpired
            if status == -2:
                raise OtpRateLimited(max(1, int(wait)), scope="auth.otp.resend.cooldown")
            if status == -3:
                raise OtpResendLimitReached

            self._deliver(phone, code)
        # logger.info("OTP resent phone=%s ip=%s", mask_phone(phone), ip)
        return OtpChallenge(challenge_id, settings.OTP_TTL, settings.OTP_RESEND_COOLDOWN)

    def verify_code(self, *, challenge_id: str, code: str, ip: str) -> str:
        """Consume the challenge and return the verified phone number."""
        key = self._key_or_expired(challenge_id)
        with _redis_guard():
            result = hit(
                [RateLimitRule("account.otp.verify.ip", ip, self._verify_ip)],
                fail_open=False,
            )
            if not result.allowed:
                raise OtpRateLimited(result.retry_after, scope=result.rule.scope)

            connection = get_connection()
            script = connection.register_script(_VERIFY_SCRIPT)
            reply = script(keys=[key], args=[settings.OTP_MAX_ATTEMPTS])
            status = reply[0]
            if status == 0:
                raise OtpChallengeExpired
            if status == -1:
                raise OtpAttemptsExceeded

            stored_mac, phone, attempts = reply[1].decode(), reply[2].decode(), int(reply[3])
            if not constant_time_compare(stored_mac, self._mac(challenge_id, phone, code)):
                if attempts >= settings.OTP_MAX_ATTEMPTS:
                    connection.delete(key)
                    raise OtpAttemptsExceeded
                raise OtpInvalidCode(settings.OTP_MAX_ATTEMPTS - attempts)

            # Single use: only the request that actually deletes the key wins.
            if connection.delete(key) != 1:
                raise OtpChallengeExpired
        # logger.info("OTP verified phone=%s ip=%s", mask_phone(phone), ip)
        return phone

    # ------------------------------------------------------------- internals
    def _enforce_send_limits(self, *, phone: str, ip: str) -> None:
        phone_id = hash_identifier(phone)
        rules = [
            RateLimitRule("auth.otp.send.ip", ip, self._send_ip),
            RateLimitRule("auth.otp.send.phone.cooldown", phone_id, self._phone_cooldown),
            RateLimitRule("auth.otp.send.phone.hour", phone_id, self._send_phone_hour),
            RateLimitRule("auth.otp.send.phone.day", phone_id, self._send_phone_day),
            RateLimitRule("auth.otp.send.global", "all", self._send_global),
        ]
        result = hit(rules, fail_open=False)
        if not result.allowed:
            # rule = result.rule
            # if rule is not None and rule.scope.endswith(".global"):
                # logger.error("Global OTP SMS budget exhausted (possible SMS pumping)")
            raise OtpRateLimited(result.retry_after, scope=result.rule.scope)

    def _deliver(self, phone: str, code: str) -> None:
        try:
            print(code)
            send_otp_sms.delay(phone, code)
        except Exception as exc:
            # logger.exception("Could not enqueue OTP SMS")
            raise OtpDeliveryFailed from exc

    def _generate_code(self) -> str:
        length = settings.OTP_LENGTH
        return f"{secrets.randbelow(10**length):0{length}d}"

    @staticmethod
    def _mac(challenge_id: str, phone: str, code: str) -> str:
        return salted_hmac(
            "account.otp.code", f"{challenge_id}:{phone}:{code}", algorithm="sha256"
        ).hexdigest()

    @staticmethod
    def _key(challenge_id: str) -> str:
        return make_key("otp", "challenge", challenge_id)

    def _key_or_expired(self, challenge_id: str) -> str:
        if not _CHALLENGE_ID_PATTERN.match(challenge_id or ""):
            raise OtpChallengeExpired
        return self._key(challenge_id)


otp_service = OtpService()
