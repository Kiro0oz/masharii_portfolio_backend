"""Custom IP-based rate throttle for contact form submissions."""

from rest_framework.throttling import SimpleRateThrottle


class ContactSubmissionThrottle(SimpleRateThrottle):
    """Limit public contact submissions to 5 requests per hour per client IP."""

    scope = "contact"
    rate = "5/hour"

    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        if not ident:
            return None
        return self.cache_format % {"scope": self.scope, "ident": ident}
