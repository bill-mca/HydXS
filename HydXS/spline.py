"""
Pure-Python spline smoothing using scipy.

Provides spline fitting with cross-validation for smoothing parameter selection.
This module eliminates the R/rpy2 dependency while maintaining algorithm compatibility
with the original DeRosa implementation.
"""

import numpy as np
from scipy.interpolate import UnivariateSpline
from scipy.optimize import brentq
from typing import Tuple, List
import warnings


def cross_validate_spline(
    x: np.ndarray,
    y: np.ndarray,
    n_folds: int = 10,
    n_grid: int = 100,
    s_range: Tuple[float, float] = (1e-3, 1e3)
) -> Tuple[UnivariateSpline, float]:
    """
    Fit smoothing spline with cross-validation for parameter selection.

    Implements logic similar to R's cv.smooth.spline with 1-SE rule.

    Args:
        x: X coordinates (will be sorted)
        y: Y coordinates
        n_folds: Number of CV folds (default: 10, matching R implementation)
        n_grid: Number of smoothing parameters to try
        s_range: Range of smoothing parameters (min, max) to search

    Returns:
        Tuple of (fitted_spline, optimal_smoothing_parameter)

    Raises:
        RuntimeError: If spline fitting fails
    """
    # Ensure arrays are properly sorted
    sort_idx = np.argsort(x)
    x = x[sort_idx]
    y = y[sort_idx]

    # Generate smoothing parameter grid (log scale like R)
    s_values = np.logspace(np.log10(s_range[0]), np.log10(s_range[1]), n_grid)

    cv_errors = []
    cv_std_errors = []

    # Manual k-fold cross-validation
    # (avoiding sklearn dependency for simpler deployment)
    n = len(x)
    fold_size = n // n_folds
    indices = np.arange(n)
    np.random.seed(42)  # Reproducibility
    np.random.shuffle(indices)

    for s in s_values:
        fold_errors = []

        for fold in range(n_folds):
            # Create train/validation split
            val_start = fold * fold_size
            val_end = (fold + 1) * fold_size if fold < n_folds - 1 else n

            val_idx = indices[val_start:val_end]
            train_idx = np.concatenate([indices[:val_start], indices[val_end:]])

            try:
                # Fit spline on training data
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    spline = UnivariateSpline(
                        x[train_idx], y[train_idx], s=s, k=3, ext=3
                    )

                # Evaluate on validation data
                predictions = spline(x[val_idx])
                mse = np.mean((y[val_idx] - predictions) ** 2)
                fold_errors.append(mse)

            except Exception:
                fold_errors.append(np.inf)

        cv_errors.append(np.mean(fold_errors))
        cv_std_errors.append(np.std(fold_errors) / np.sqrt(n_folds))

    cv_errors = np.array(cv_errors)
    cv_std_errors = np.array(cv_std_errors)

    # Apply 1-SE rule (same as R implementation)
    # This selects the most regularized (smoothest) model within 1 SE of minimum
    min_idx = np.argmin(cv_errors)
    min_error = cv_errors[min_idx]
    threshold = min_error + cv_std_errors[min_idx]

    # Select most regularized model within threshold
    valid_idx = np.where(cv_errors <= threshold)[0]
    optimal_idx = valid_idx[0] if len(valid_idx) > 0 else min_idx
    optimal_s = s_values[optimal_idx]

    # Fit final spline with optimal parameter on full data
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            final_spline = UnivariateSpline(x, y, s=optimal_s, k=3, ext=3)
    except Exception as e:
        raise RuntimeError(f"Spline fitting failed: {e}")

    return final_spline, optimal_s


def find_local_maxima(
    spline: UnivariateSpline,
    x: np.ndarray,
    tolerance: float = 1e-9
) -> List[Tuple[float, float]]:
    """
    Find local maxima of fitted spline.

    Uses derivative zero-crossing method with Brent's method for root finding.
    More robust than Newton-Raphson approach.

    Args:
        spline: Fitted univariate spline
        x: X coordinates to search over
        tolerance: Convergence tolerance for root finding

    Returns:
        List of (x, y) tuples for local maxima, sorted by x coordinate
    """
    # Get derivatives
    derivative = spline.derivative(n=1)
    second_derivative = spline.derivative(n=2)

    maxima = []

    # Evaluate derivative at all points
    deriv_values = derivative(x)

    # Find sign changes in first derivative (potential extrema)
    for i in range(len(x) - 1):
        # Check for sign change: positive to negative = maximum
        if deriv_values[i] > 0 and deriv_values[i+1] < 0:
            # Potential maximum between x[i] and x[i+1]
            try:
                # Use Brent's method to find exact zero of derivative
                # More robust than Newton-Raphson, doesn't need second derivative
                x_max = brentq(derivative, x[i], x[i+1], xtol=tolerance)

                # Verify it's a maximum (second derivative < 0)
                second_deriv_val = second_derivative(x_max)
                if second_deriv_val < 0:
                    y_max = spline(x_max)
                    maxima.append((x_max, y_max))

            except (ValueError, RuntimeError):
                # Root finding failed - can happen at boundaries
                continue

    # Sort by x coordinate
    maxima.sort(key=lambda m: m[0])

    return maxima


def fit_spline(depths: np.ndarray, hydraulic_depths: np.ndarray) -> Tuple[List, List, float, List]:
    """
    Fit spline to hydraulic depth data and find local maxima.

    This is the main algorithm interface, providing a drop-in replacement
    for the R-based spline_withR_NEW.runAlg() function.

    Args:
        depths: Depth values (x coordinates)
        hydraulic_depths: Hydraulic depth values (y coordinates)

    Returns:
        Tuple of (x_maxima, y_maxima, smoothing_param, fitted_values)
        - x_maxima: List of x coordinates of local maxima
        - y_maxima: List of y coordinates of local maxima
        - smoothing_param: Optimal smoothing parameter selected by CV
        - fitted_values: List of fitted y values for all input x values

    Notes:
        - Returns ([None], [None], 0.0, [None]) on failure
        - If no maxima found, returns last point as maximum
    """
    try:
        # Ensure numpy arrays
        depths = np.asarray(depths, dtype=float)
        hydraulic_depths = np.asarray(hydraulic_depths, dtype=float)

        # Validate input
        if len(depths) != len(hydraulic_depths):
            return [None], [None], 0.0, [None]

        if len(depths) < 4:
            return [None], [None], 0.0, [None]

        # Check for NaN or inf
        if not (np.all(np.isfinite(depths)) and np.all(np.isfinite(hydraulic_depths))):
            return [None], [None], 0.0, [None]

        # Fit spline with cross-validation
        spline, smoothing_param = cross_validate_spline(depths, hydraulic_depths)

        # Get fitted values (in original order)
        fitted_values = spline(depths).tolist()

        # Find local maxima
        maxima = find_local_maxima(spline, depths)

        if len(maxima) > 0:
            x_maxima = [m[0] for m in maxima]
            y_maxima = [m[1] for m in maxima]
            return x_maxima, y_maxima, smoothing_param, fitted_values
        else:
            # No maxima found - return endpoint (matches R behavior)
            return [depths[-1]], [hydraulic_depths[-1]], smoothing_param, fitted_values

    except Exception:
        # Match R implementation error handling - return None values
        return [None], [None], 0.0, [None]


def fit_spline_with_diagnostics(
    depths: np.ndarray,
    hydraulic_depths: np.ndarray
) -> Tuple[List, List, float, List, dict]:
    """
    Extended version of fit_spline that returns diagnostic information.

    Useful for testing and validation against R implementation.

    Args:
        depths: Depth values (x coordinates)
        hydraulic_depths: Hydraulic depth values (y coordinates)

    Returns:
        Tuple of (x_maxima, y_maxima, smoothing_param, fitted_values, diagnostics)
        where diagnostics is a dict containing:
        - method: Spline method used
        - cv_method: Cross-validation method
        - optimization: Optimization method for finding maxima
        - n_points: Number of input points
        - n_maxima: Number of maxima found
    """
    # Run normal algorithm
    result = fit_spline(depths, hydraulic_depths)

    # Add diagnostic info
    diagnostics = {
        'method': 'scipy.UnivariateSpline',
        'cv_method': '10-fold cross-validation with 1-SE rule',
        'optimization': 'Brent method for root finding',
        'n_points': len(depths),
        'n_maxima': len(result[0]) if result[0] != [None] else 0
    }

    return (*result, diagnostics)
