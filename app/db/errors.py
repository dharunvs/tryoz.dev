"""Stable application errors for database persistence failures."""


class PersistenceError(RuntimeError):
    """A database operation could not be completed."""


class PersistenceQueryError(PersistenceError):
    """A database read or search query failed."""


class PersistenceWriteError(PersistenceError):
    """A database replacement transaction failed and was rolled back."""
