"""Sanitized exceptions crossing application boundaries."""


class ProviderError(Exception):
    """The public joke provider could not supply a valid joke."""


class StorageError(Exception):
    """DynamoDB could not complete a requested operation."""


class ScoringError(Exception):
    """Bedrock scoring failed after its permitted retry policy."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class _RetryableScoringFault(Exception):
    def __init__(self, code: str) -> None:
        self.code = code


class _TerminalScoringFault(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
