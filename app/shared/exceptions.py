class AppError(Exception):
    """
    Base exception for application-level errors.
    """

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ValidationError(AppError):
    """
    Raised when user input or business data is invalid.
    Example: missing title, negative price, invalid quantity.
    """


class NotFoundError(AppError):
    """
    Raised when a requested entity does not exist.
    Example: book_id, customer_id, order_id not found.
    """


class DatabaseError(AppError):
    """
    Raised when a database operation fails.
    Example: commit failed, connection issue.
    """