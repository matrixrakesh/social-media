class DomainError(Exception):
    """Base domain exception with explicit machine-readable error code."""

    def __init__(self, detail: str, code: str = "domain_error"):
        self.detail = detail
        self.code = code
        super().__init__(detail)


class DomainConflictError(DomainError):
    """Raised when an operation conflicts with existing domain state."""

    def __init__(self, detail: str, code: str = "conflict"):
        super().__init__(detail=detail, code=code)


class DomainPermissionError(DomainError):
    """Raised when privacy, blocking, or ownership rules deny access."""

    def __init__(self, detail: str, code: str = "permission_denied"):
        super().__init__(detail=detail, code=code)
