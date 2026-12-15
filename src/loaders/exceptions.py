
"""Shared exceptions for external data loaders."""


class LoaderError(Exception):
    """Base exception for all loader-related errors."""


class LoaderConfigurationError(LoaderError):
    """Raised when a loader has invalid or incomplete configuration."""


class SourceAccessError(LoaderError):
    """Raised when an external data source cannot be accessed or parsed."""


class LoaderExecutionError(LoaderError):
    """Raised when an unexpected error occurs during loader execution."""


class SourceTooLargeError(LoaderError):
    """Raised when the source data exceeds the supported size."""
