# Backlog

## Background

We're going to overhaul and modernise this codebase to allow a new era of research. I'm taking over development and I have a different approach to the previous developer. 

Principles:
 - For the development and testing phase, follow UNIX principles. We'll write concise pieces of software that accept text as input from the STDIN or, optionally, can be pointed at a file. 
 - "data wraggling" should be handled by the user using off-the-shelf tools rather than us maintaining a bespoke codebase to connect a specific output format to our scripts.
 - Data to be input in the simplest format just streams of delimited X, Y coordinates (see the `cross-section-*.csv` files in the test data file) 

Vision:
 - I'd like to eventually get the code to run as a QGIS plugin. 

## Tasks
 1. [x] Remove `pdb.set_trace()` and other evidence of debugging work that shouldn't be in the release branch (print statements for example)
 2. [x] Update to Python 3.9+ and pin dependency versions
 3. [x] Simplify the program by making it expect cross-section data in the simplest format. Remove as much code as you can by expecting the user to provide data that is ready to analyse. The program should not need pandas as the data is simple vectors and does not need to be handled as data frames.
 4. [x] Fix any deprecations.
 5. [x] Add comprehensive tests. As it is, because of the complex dependencies, you may be unable to get the code running. If you can't get the code running please still write tests that are currently failing.
 6. [x] Implement proper error handling + logging
 7. [x] Edit this backlog file writing a plan for the steps that would be taken to eliminate the R dependency

## Plan to Eliminate R Dependency

### Background

The current implementation uses R (via rpy2) exclusively for spline smoothing with cross-validation to select smoothing parameters. This creates:
- Complex deployment (requires both Python and R runtimes)
- Platform-specific compilation issues (rpy2)
- Maintenance burden
- Dependency on R package versions

### Current R Usage Analysis

The R code in `spline_withR_NEW.py` performs:
1. **Cross-validation for smoothing parameter selection** (10-fold CV)
2. **Spline fitting** using `smooth.spline()` with selected smoothing parameter
3. **Newton-Raphson optimization** to find local maxima in the smoothed curve
4. **Derivative calculations** for the fitted spline

### Proposed Python Replacement Strategy

#### Phase 1: Direct scipy Replacement (Quick Win)

**Objective:** Replace R spline with scipy.interpolate while maintaining algorithm integrity

**Steps:**
1. Use `scipy.interpolate.UnivariateSpline` which supports:
   - Smoothing parameter control via `s` parameter
   - Cross-validation for parameter selection
   - Derivative calculations via `derivative()` method

2. Implement cross-validation in Python:
   ```python
   from scipy.interpolate import UnivariateSpline
   from sklearn.model_selection import KFold
   import numpy as np

   def cv_spline_fit(x, y, n_folds=10, s_range=None):
       """
       Cross-validation to select optimal smoothing parameter.
       Similar to R's cv.smooth.spline but using scipy.
       """
       if s_range is None:
           s_range = np.logspace(-2, 2, 100)

       kf = KFold(n_splits=n_folds, shuffle=True)
       cv_errors = []

       for s in s_range:
           fold_errors = []
           for train_idx, val_idx in kf.split(x):
               spline = UnivariateSpline(x[train_idx], y[train_idx], s=s)
               predictions = spline(x[val_idx])
               error = np.mean((y[val_idx] - predictions) ** 2)
               fold_errors.append(error)
           cv_errors.append(np.mean(fold_errors))

       # Use 1-SE rule like R implementation
       min_error = np.min(cv_errors)
       se = np.std(cv_errors) / np.sqrt(n_folds)
       threshold = min_error + se

       # Select most regularized model within 1-SE
       optimal_s = s_range[cv_errors <= threshold][0]

       return UnivariateSpline(x, y, s=optimal_s)
   ```

3. Replace Newton-Raphson with scipy.optimize:
   ```python
   from scipy.optimize import brentq, minimize_scalar

   def find_local_maxima(spline, x_range):
       """Find local maxima of spline using scipy optimization."""
       derivative = spline.derivative()

       # Find zero crossings of derivative
       candidates = []
       for i in range(len(x_range) - 1):
           if derivative(x_range[i]) * derivative(x_range[i+1]) < 0:
               # Sign change indicates potential extremum
               try:
                   root = brentq(derivative, x_range[i], x_range[i+1])
                   # Check if it's a maximum (second derivative < 0)
                   if spline.derivative(n=2)(root) < 0:
                       candidates.append(root)
               except:
                   continue

       return candidates
   ```

**Estimated effort:** 2-3 days
**Risk:** Low - scipy is well-tested and similar to R's smooth.spline

#### Phase 2: Modern Smoothing Alternatives (Better Approach)

**Objective:** Explore modern Python-native smoothing techniques that may outperform splines

**Options to evaluate:**

1. **Gaussian Process Regression** (scikit-learn)
   - Probabilistic smoothing with uncertainty quantification
   - Automatic hyperparameter tuning
   - More flexible than splines
   ```python
   from sklearn.gaussian_process import GaussianProcessRegressor
   from sklearn.gaussian_process.kernels import RBF, WhiteKernel
   ```

2. **LOESS/LOWESS** (statsmodels)
   - Local regression smoothing
   - Well-suited for non-parametric trends
   - Less sensitive to smoothing parameter
   ```python
   from statsmodels.nonparametric.smoothers_lowess import lowess
   ```

3. **Savitzky-Golay Filter** (scipy)
   - Polynomial smoothing filter
   - Preserves features better than simple smoothing
   - Fast computation
   ```python
   from scipy.signal import savgol_filter
   ```

**Evaluation criteria:**
- Accuracy compared to R implementation
- Computational efficiency
- Robustness to different cross-section shapes
- Ease of parameter tuning

**Estimated effort:** 1-2 weeks for evaluation
**Risk:** Medium - need to validate against existing results

#### Phase 3: Testing and Validation

**Critical validation steps:**

1. **Create validation dataset:**
   - Use existing test data with known R results
   - Include diverse cross-section shapes:
     - Simple V-channels
     - Compound channels
     - Multi-channel sections
     - Irregular geometries

2. **Comparison metrics:**
   - Bankfull elevation difference (absolute and %)
   - Left/right bank position differences
   - Computational time
   - Numerical stability

3. **Acceptance criteria:**
   - <5% difference in bankfull elevation for 90% of test cases
   - <10% difference in all cases
   - No increase in computational time
   - No regressions in edge case handling

**Estimated effort:** 1 week
**Risk:** Medium - may reveal edge cases

#### Phase 4: Implementation and Integration

**Steps:**

1. Create new module `HydXS/spline_python.py` with pure-Python implementation
2. Add feature flag to toggle between R and Python implementations:
   ```python
   # In BankFullDetection_NEW.py
   try:
       if USE_PYTHON_SPLINE:
           from .spline_python import runAlg as splineR
       else:
           from .spline_withR_NEW import runAlg as splineR
   except ImportError:
       # Fallback to Python if R not available
       from .spline_python import runAlg as splineR
   ```

3. Update documentation and dependencies
4. Deprecation notice for R version
5. Remove R code after 1-2 release cycles

**Estimated effort:** 3-5 days
**Risk:** Low - incremental migration reduces risk

### Detailed Implementation: Phase 1 (Recommended Starting Point)

Here's a complete implementation plan for Phase 1:

**File: `HydXS/spline_python.py`**

```python
"""
Pure-Python spline smoothing replacement for R implementation.
Uses scipy for spline fitting and cross-validation.
"""

import numpy as np
from scipy.interpolate import UnivariateSpline
from scipy.optimize import brentq
from sklearn.model_selection import KFold
from typing import Tuple, List


def cv_smooth_spline(
    x: np.ndarray,
    y: np.ndarray,
    n_folds: int = 10,
    n_grid: int = 100,
    s_range: Tuple[float, float] = (1e-2, 1e2)
) -> Tuple[UnivariateSpline, float]:
    """
    Fit smoothing spline with cross-validation for parameter selection.

    Implements similar logic to R's cv.smooth.spline with 1-SE rule.

    Args:
        x: X coordinates
        y: Y coordinates
        n_folds: Number of CV folds
        n_grid: Number of smoothing parameters to try
        s_range: Range of smoothing parameters (min, max)

    Returns:
        Tuple of (fitted spline, optimal smoothing parameter)
    """
    # Generate smoothing parameter grid (log scale like R)
    s_values = np.logspace(np.log10(s_range[0]), np.log10(s_range[1]), n_grid)

    cv_errors = []
    cv_std_errors = []

    # Cross-validation
    kf = KFold(n_splits=n_folds, shuffle=True, random_state=42)

    for s in s_values:
        fold_errors = []

        for train_idx, val_idx in kf.split(x):
            try:
                spline = UnivariateSpline(
                    x[train_idx], y[train_idx], s=s, k=3
                )
                predictions = spline(x[val_idx])
                mse = np.mean((y[val_idx] - predictions) ** 2)
                fold_errors.append(mse)
            except:
                fold_errors.append(np.inf)

        cv_errors.append(np.mean(fold_errors))
        cv_std_errors.append(np.std(fold_errors) / np.sqrt(n_folds))

    cv_errors = np.array(cv_errors)
    cv_std_errors = np.array(cv_std_errors)

    # Apply 1-SE rule
    min_idx = np.argmin(cv_errors)
    min_error = cv_errors[min_idx]
    threshold = min_error + cv_std_errors[min_idx]

    # Select most regularized model within threshold
    valid_idx = np.where(cv_errors <= threshold)[0]
    optimal_idx = valid_idx[0] if len(valid_idx) > 0 else min_idx
    optimal_s = s_values[optimal_idx]

    # Fit final spline with optimal parameter
    final_spline = UnivariateSpline(x, y, s=optimal_s, k=3)

    return final_spline, optimal_s


def find_local_maxima(
    spline: UnivariateSpline,
    x: np.ndarray
) -> List[Tuple[float, float]]:
    """
    Find local maxima of fitted spline.

    Args:
        spline: Fitted univariate spline
        x: X coordinates to search over

    Returns:
        List of (x, y) tuples for local maxima
    """
    derivative = spline.derivative(n=1)
    second_derivative = spline.derivative(n=2)

    maxima = []

    # Find sign changes in first derivative
    deriv_values = derivative(x)

    for i in range(len(x) - 1):
        if deriv_values[i] > 0 and deriv_values[i+1] < 0:
            # Potential maximum between x[i] and x[i+1]
            try:
                # Find exact zero of derivative
                x_max = brentq(derivative, x[i], x[i+1])

                # Verify it's a maximum (second derivative < 0)
                if second_derivative(x_max) < 0:
                    y_max = spline(x_max)
                    maxima.append((x_max, y_max))
            except:
                continue

    return maxima


def runAlg(depts: np.ndarray, HydDept: np.ndarray) -> Tuple[List, List, float, List]:
    """
    Main algorithm matching R implementation interface.

    Args:
        depts: Depth values (x coordinates)
        HydDept: Hydraulic depth values (y coordinates)

    Returns:
        Tuple of (x_maxima, y_maxima, smoothing_param, fitted_values)
    """
    try:
        # Ensure numpy arrays
        depts = np.array(depts)
        HydDept = np.array(HydDept)

        # Fit spline with cross-validation
        spline, spar = cv_smooth_spline(depts, HydDept)

        # Get fitted values
        fitted_values = spline(depts).tolist()

        # Find local maxima
        maxima = find_local_maxima(spline, depts)

        if len(maxima) > 0:
            x_maxima = [m[0] for m in maxima]
            y_maxima = [m[1] for m in maxima]
            return x_maxima, y_maxima, spar, fitted_values
        else:
            # No maxima found - return endpoint
            return [depts[-1]], [HydDept[-1]], spar, fitted_values

    except Exception as e:
        # Match R implementation error handling
        return [None], [None], 0.0, [None]
```

### Testing Strategy for Python Implementation

1. **Unit tests for each component:**
   - CV spline fitting
   - Maxima finding
   - Edge cases (flat lines, monotonic, etc.)

2. **Integration tests:**
   - Compare with R results on test_data files
   - Benchmark performance
   - Test numerical stability

3. **Acceptance test:**
   - Run full HydXS pipeline with both R and Python
   - Compare bankfull results
   - Document any differences

### Migration Timeline

**Week 1-2:** Implement Phase 1 (scipy replacement)
**Week 3:** Testing and validation
**Week 4:** Code review and refinement
**Week 5:** Beta release with both implementations
**Week 6-8:** Community testing and feedback
**Week 9:** Final release with Python as default
**Week 12:** Deprecate R dependency

### Risks and Mitigation

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| scipy results differ significantly | High | Medium | Extensive validation, keep R as fallback |
| Performance degradation | Medium | Low | Profile and optimize, scipy is fast |
| Edge cases not handled | Medium | Medium | Comprehensive test suite |
| User resistance | Low | Low | Gradual migration, clear documentation |

### Success Criteria

- ✅ All tests pass with Python implementation
- ✅ <5% difference in bankfull results vs R
- ✅ Deployment complexity reduced (no R required)
- ✅ Documentation updated
- ✅ Community adoption (measured by GitHub stars/issues)

