"""Client IP resolution shared by rate limiting and logging."""

import ipaddress
from django.http import HttpRequest

UNKNOWN_IP = "unknown"


def _parse_ip(raw: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        return ipaddress.ip_address(raw.strip())
    except ValueError:
        return None


def get_client_ip(request: HttpRequest) -> str:
    """
    Return a normalised client IP usable as a rate-limit key.

    ``settings.CLIENT_IP_HEADER`` (e.g. ``"HTTP_X_REAL_IP"``) must be set ONLY
    when every request reaches Django through a reverse proxy that overwrites
    that header. Otherwise a client can spoof it and dodge every limit.

    * IPv4-mapped IPv6 addresses are converted to IPv4.
    * IPv6 addresses are collapsed to their /64 network, because a single
      subscriber normally controls a whole /64.
    """
    address = _parse_ip(request.META.get("REMOTE_ADDR", ""))
    if address is None:
        return UNKNOWN_IP
    if address.version == 6:
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)
        network = ipaddress.ip_network(f"{address}/64", strict=False)
        return str(network.network_address)
    return str(address)