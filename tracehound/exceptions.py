"""
Tracehound SDK Exceptions

This module defines all custom exceptions used by the Tracehound SDK.
These exceptions provide clear error messages to help users debug issues.
"""


class TracehoundError(Exception):
    """
    Base exception for all Tracehound SDK errors.

    All Tracehound exceptions inherit from this class, making it easy
    to catch any SDK-related error:

    Example:
        >>> try:
        ...     client.get_positions()
        ... except TracehoundError as e:
        ...     print(f"Tracehound error: {e}")
    """
    pass


class TracehoundAPIError(TracehoundError):
    """
    API request failed.

    This exception is raised when an API request fails for any reason
    not covered by more specific exceptions.

    Attributes:
        message: Human-readable error description
        status_code: HTTP status code (if available)
        response_body: Raw response body (if available)
    """

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response_body: str | None = None
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_body = response_body

    def __str__(self) -> str:
        if self.status_code:
            return f"[{self.status_code}] {self.message}"
        return self.message


class AuthenticationError(TracehoundAPIError):
    """
    Authentication failed - invalid or expired API key.

    This exception is raised when:
    - API key is missing
    - API key is invalid
    - API key has expired
    - API key lacks required permissions

    Example:
        >>> try:
        ...     client.get_positions()
        ... except AuthenticationError:
        ...     print("Please check your API key")
    """

    def __init__(self, message: str = "Authentication failed - invalid API key"):
        super().__init__(message, status_code=401)


class RateLimitError(TracehoundAPIError):
    """
    Rate limit exceeded.

    This exception is raised when you've made too many requests.
    The SDK does not automatically retry - implement your own backoff logic.

    Attributes:
        retry_after: Seconds to wait before retrying (if provided by API)

    Example:
        >>> try:
        ...     client.get_positions()
        ... except RateLimitError as e:
        ...     time.sleep(e.retry_after or 60)
    """

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: int | None = None
    ):
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


class NotFoundError(TracehoundAPIError):
    """
    Resource not found.

    This exception is raised when:
    - Requested account does not exist
    - Requested position does not exist
    - Endpoint does not exist

    Example:
        >>> try:
        ...     client.get_account_aggregate("0xinvalid...")
        ... except NotFoundError:
        ...     print("Account not found in our database")
    """

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class ValidationError(TracehoundError):
    """
    Data validation failed.

    This exception is raised when:
    - Request parameters are invalid
    - Response data doesn't match expected schema
    - Input validation fails

    Example:
        >>> try:
        ...     client.get_positions(limit=-1)
        ... except ValidationError as e:
        ...     print(f"Invalid parameter: {e}")
    """

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field

    def __str__(self) -> str:
        if self.field:
            return f"Validation error on field '{self.field}': {self.message}"
        return f"Validation error: {self.message}"


class ConnectionError(TracehoundError):
    """
    Connection to Tracehound service failed.

    This exception is raised when:
    - Network is unavailable
    - Service is down
    - Connection timeout
    - DNS resolution failed
    """

    def __init__(self, message: str = "Failed to connect to Tracehound service"):
        super().__init__(message)
