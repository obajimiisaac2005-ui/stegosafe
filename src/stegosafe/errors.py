"""StegoSafe exception hierarchy."""


class StegoSafeError(Exception):
    """Base class for all StegoSafe errors."""


class ContainerError(StegoSafeError):
    """The payload container is malformed, truncated, or unsupported."""


class AuthenticationError(StegoSafeError):
    """Wrong password, or the data was corrupted or tampered with."""


class MediaError(StegoSafeError):
    """The audio file is unreadable or unsupported."""


class CapacityError(StegoSafeError):
    """The payload does not fit in the carrier audio."""
