class OtpError(Exception):
    """Base class; ``code`` is the machine-readable error sent to the client."""

    code = "otp_error"


class OtpRateLimited(OtpError):
    code = "rate_limited"

    def __init__(self, retry_after: int, *, scope: str) -> None:
        super().__init__(f"rate limited by {scope}")
        self.retry_after = retry_after
        self.scope = scope

    @property
    def is_global(self) -> bool:
        """True when the global SMS budget (not this user) was exhausted."""
        return self.scope.endswith(".global")


class OtpChallengeExpired(OtpError):
    code = "challenge_expired"


class OtpInvalidCode(OtpError):
    code = "invalid_code"

    def __init__(self, attempts_left: int) -> None:
        super().__init__("invalid code")
        self.attempts_left = attempts_left


class OtpAttemptsExceeded(OtpError):
    code = "attempts_exceeded"


class OtpResendLimitReached(OtpError):
    code = "resend_limit_reached"


class OtpDeliveryFailed(OtpError):
    code = "delivery_failed"


class OtpUnavailable(OtpError):
    """Redis (the only OTP store) is unreachable. Fail closed."""

    code = "service_unavailable"
