class InvalidTaskStateError(Exception):
    pass


class DuplicateTaskError(Exception):
    pass


class InsufficientBenchmarkDataError(ValueError):
    pass


class NoMatchingBenchmarkResultsError(ValueError):
    pass
