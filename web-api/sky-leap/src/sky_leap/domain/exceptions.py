from uuid import UUID


class DomainError(Exception):
    """Base class for business-rule violations raised by the domain layer."""


class InvalidEmailError(DomainError):

    def __init__(self, value: str):
        self.value = value

    def __str__(self):
        return f"Invalid email: {self.value!r}"


class InvalidProfileError(DomainError):

    def __init__(self, field: str, value: object):
        self.field = field
        self.value = value

    def __str__(self):
        return f"Invalid profile field {self.field!r}: {self.value!r}"


class OwnerNotFoundError(DomainError):

    def __init__(self, owner_id: UUID):
        self.owner_id = owner_id

    def __str__(self):
        return f"Owner not found: {self.owner_id}"


class OwnerAlreadyExistsError(DomainError):

    def __init__(self, owner_id: UUID):
        self.owner_id = owner_id

    def __str__(self):
        return f"Owner already exists: {self.owner_id}"


class PortfolioNotFoundError(DomainError):
    """No portfolio exists for the configured owner."""


class InvalidPortfolioError(DomainError):
    """The stored portfolio does not match the public schema."""


class PortfolioUnavailableError(DomainError):
    """The portfolio could not be read from storage."""


class PortfolioVersionConflictError(DomainError):
    """The section changed since it was loaded."""
