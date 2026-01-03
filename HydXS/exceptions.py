"""
Custom exceptions for HydXS.
"""


class HydXSError(Exception):
    """Base exception for all HydXS errors."""
    pass


class InputDataError(HydXSError):
    """Exception raised for errors in input data."""

    def __init__(self, message: str, data_info: dict = None):
        self.message = message
        self.data_info = data_info or {}
        super().__init__(self.message)

    def __str__(self):
        base = f"InputDataError: {self.message}"
        if self.data_info:
            details = ", ".join(f"{k}={v}" for k, v in self.data_info.items())
            return f"{base} ({details})"
        return base


class CalculationError(HydXSError):
    """Exception raised when bankfull calculation fails."""

    def __init__(self, message: str, cross_section_id: int = None):
        self.message = message
        self.cross_section_id = cross_section_id
        super().__init__(self.message)

    def __str__(self):
        if self.cross_section_id is not None:
            return f"CalculationError [XS {self.cross_section_id}]: {self.message}"
        return f"CalculationError: {self.message}"


class BoundaryHitError(CalculationError):
    """Exception raised when bankfull detection hits cross-section boundary."""

    def __init__(
        self,
        left_boundary: bool = False,
        right_boundary: bool = False,
        cross_section_id: int = None
    ):
        self.left_boundary = left_boundary
        self.right_boundary = right_boundary

        boundaries = []
        if left_boundary:
            boundaries.append("left")
        if right_boundary:
            boundaries.append("right")

        message = f"Bankfull detection hit {' and '.join(boundaries)} boundary"
        super().__init__(message, cross_section_id)


class ConvergenceError(CalculationError):
    """Exception raised when spline fitting or optimization doesn't converge."""

    def __init__(self, message: str = "Algorithm failed to converge", iterations: int = None):
        self.iterations = iterations
        if iterations is not None:
            message = f"{message} after {iterations} iterations"
        super().__init__(message)


class DependencyError(HydXSError):
    """Exception raised when required dependencies are missing."""

    def __init__(self, dependency: str, message: str = None):
        self.dependency = dependency
        if message is None:
            message = f"Required dependency '{dependency}' is not available"
        self.message = message
        super().__init__(self.message)


class ValidationError(HydXSError):
    """Exception raised when data validation fails."""

    def __init__(self, message: str, validation_details: dict = None):
        self.message = message
        self.validation_details = validation_details or {}
        super().__init__(self.message)

    def __str__(self):
        base = f"ValidationError: {self.message}"
        if self.validation_details:
            details = ", ".join(f"{k}={v}" for k, v in self.validation_details.items())
            return f"{base} ({details})"
        return base
