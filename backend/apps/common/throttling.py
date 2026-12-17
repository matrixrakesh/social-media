from rest_framework.throttling import UserRateThrottle, AnonRateThrottle


class AuthRateThrottle(AnonRateThrottle):
    scope = "auth"


class WriteRateThrottle(UserRateThrottle):
    scope = "write"


class SearchRateThrottle(UserRateThrottle):
    scope = "search"


class MessageRateThrottle(UserRateThrottle):
    scope = "messages"
