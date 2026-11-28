"""The error of the packaging tool."""


class PackagingError(Exception):
    """Raised when an artifact cannot be built.

    The message names the reason of the failure, so that the build log says
    what is wrong without a traceback.
    """
