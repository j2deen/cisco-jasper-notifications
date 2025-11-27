"""
Custom exceptions for Cisco Jasper push notification handling.
"""


class JasperNotificationError(Exception):
    """Base exception for all Jasper notification errors."""
    pass


class ValidationError(JasperNotificationError):
    """Raised when validation of webhook request fails."""
    pass


class SignatureError(ValidationError):
    """Raised when HMAC signature verification fails."""
    pass


class PayloadError(JasperNotificationError):
    """Raised when payload parsing or structure is invalid."""
    pass


class ConfigurationError(JasperNotificationError):
    """Raised when configuration is missing or invalid."""
    pass
