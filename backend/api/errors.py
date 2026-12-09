class ApiError(Exception):
    """An error with a message that is safe to show to the user."""

    def __init__(self, message, status=400, code="invalid_request"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
