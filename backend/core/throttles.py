from django.conf import settings
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle


def _throttling_disabled() -> bool:
    return bool(getattr(settings, "IS_TESTING", False)) and not bool(
        getattr(settings, "ENABLE_THROTTLING_IN_TESTS", False)
    )


class ConditionalAnonRateThrottle(AnonRateThrottle):
    def allow_request(self, request, view):
        if _throttling_disabled():
            return True
        return super().allow_request(request, view)


class ConditionalUserRateThrottle(UserRateThrottle):
    def allow_request(self, request, view):
        if _throttling_disabled():
            return True
        return super().allow_request(request, view)


class ConditionalScopedRateThrottle(ScopedRateThrottle):
    def allow_request(self, request, view):
        if _throttling_disabled():
            return True
        return super().allow_request(request, view)
