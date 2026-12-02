class ApiError(Exception):
    """A request to an external API failed.

    status_code is None when no usable HTTP response was received.
    """

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
