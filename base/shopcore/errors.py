class DomainError(Exception):
    code = "domain_error"


class NotFound(DomainError):
    code = "not_found"


class ValidationError(DomainError):
    code = "validation_error"

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        if code:
            self.code = code


class InsufficientStock(DomainError):
    code = "insufficient_stock"


class InvalidTransition(DomainError):
    code = "invalid_transition"
