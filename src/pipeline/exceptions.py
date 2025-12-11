# pipeline/exceptions.py


class PipelineError(Exception):
    """Base class for all pipeline-related errors."""

    pass


class StepNotFoundError(PipelineError):
    """Raised when a requested step does not exist."""

    pass


class DependencyError(PipelineError):
    """Raised when a dependency cannot be resolved, is missing, or is cyclic."""

    pass


class ArgumentError(PipelineError):
    """Raised when a step receives invalid, missing, or unexpected arguments."""

    pass
