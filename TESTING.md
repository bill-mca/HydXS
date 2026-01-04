# Testing Status and Future Roadmap

## Current State

This minimal research branch **has no automated tests**. The test suite was intentionally removed during the minimalist streamlining to focus purely on algorithm development and experimentation.

## What Was Deleted

During the minimalist refactoring (commit `fe9b85b`), we deleted **673 lines of tests** across 4 test files:

### Test Files Removed

#### 1. `test_bankfull_detection.py` (317 lines)
**Status:** Functions have been renamed, tests would need updates

Unit tests for core bankfull detection algorithm:
- **Geometric helpers**: `cmp`, `WTable`, `hdepth`, `diff_n`
- **Analysis functions**: `local_maxmin`, `calc_hyd_outputs`
- **Edge case handling**: Empty polygons, single points, boundary conditions

**Example tests:**
```python
def test_wtable_creates_horizontal_line()
def test_hdepth_creates_box()
def test_diff_n_detects_local_maximum()
def test_local_maxmin_finds_peaks_and_valleys()
def test_calc_hyd_outputs_with_multichannel()
```

**Value:** These tests documented expected behavior of geometric calculations and would catch regressions in the core algorithm.

#### 2. `test_spline_python.py` (409 lines)
**Status:** Most valuable tests - focused on scipy implementation

Comprehensive tests for the pure-Python spline implementation:
- **Cross-validation accuracy**: 10+ tests verifying CV parameter selection
- **Maxima detection**: Tests for finding local maxima in splines
- **Numerical accuracy**: Comparison with known results
- **Edge cases**: Handling of degenerate inputs, flat regions, noise
- **R compatibility**: Validation that scipy matches R behavior

**Example tests:**
```python
def test_cv_smooth_spline_basic()
def test_cv_smooth_spline_1se_rule()
def test_find_local_maxima_simple_parabola()
def test_find_local_maxima_multiple_peaks()
def test_runAlg_handles_nan_input()
def test_runAlg_matches_r_implementation()
```

**Value:** These were the **most valuable tests** - they validated the core algorithm that replaced R, documented expected numerical behavior, and would prevent regressions during algorithm improvements.

#### 3. `test_simple_interface.py` (277 lines)
**Status:** No longer relevant - interface was deleted

Tests for the CLI/UNIX-style interface that no longer exists:
- CSV parsing and validation
- Command-line argument handling
- File I/O operations

**Value:** No longer applicable since `simple_interface.py` was deleted.

#### 4. `integration_tests/hydxs_integration_test.py` (37 lines)
**Status:** Outdated - tested deleted pipeline code

End-to-end integration tests for the full data processing pipeline.

**Value:** Not applicable - the complex pipeline was replaced with simple `process_cross_sections.py`.

### Test Infrastructure Removed

- `pytest.ini` - pytest configuration
- `tests/README.md` - test documentation
- `tests/__init__.py` - package markers

## What We Lost

### High Value
- ✓ **35+ tests for spline algorithm** - documented numerical behavior and accuracy
- ✓ **Unit tests for geometric calculations** - validated core math
- ✓ **Edge case coverage** - tested boundary conditions and error handling
- ✓ **Regression prevention** - would catch bugs introduced during refactoring

### Low Value (No Longer Relevant)
- ✗ Tests for deleted CLI interface
- ✗ Tests for deleted pipeline code
- ✗ Tests requiring R/rpy2 dependencies

## Current Testing Strategy

**Manual/Implicit Testing:**
We use `process_cross_sections.py` as a validation tool:
- Processes 6 real cross-sections from `test_data/`
- Generates visualizations in `visualizations/`
- Proves end-to-end functionality
- Visual inspection confirms correct bankfull detection

**Coverage:**
- ✓ Happy path with real data
- ✓ Various cross-section geometries (70 to 1002 points, 1-9 channels)
- ✗ Edge cases (empty data, invalid inputs, numerical edge cases)
- ✗ Regression detection
- ✗ Algorithm correctness validation

## Bringing Back Testing Rigor

When development needs more robust testing, here's the recommended approach:

### Phase 1: Minimal Core Tests (Quick Win)

Create `tests/test_core.py` with essential tests:

```python
import pytest
import numpy as np
from HydXS import detect_bankfull
from HydXS.spline import fit_spline, find_local_maxima

class TestSplineCore:
    """Most important: validate spline algorithm"""

    def test_fit_spline_simple_parabola(self):
        """Spline should find maximum of parabola"""
        x = np.linspace(0, 10, 50)
        y = -(x - 5)**2 + 10  # Maximum at x=5, y=10

        x_max, y_max, spar, fitted = fit_spline(x, y)

        assert len(x_max) == 1
        assert abs(x_max[0] - 5.0) < 0.1  # Found near x=5
        assert abs(y_max[0] - 10.0) < 0.5  # Found near y=10

    def test_fit_spline_handles_invalid_input(self):
        """Should gracefully handle bad inputs"""
        result = fit_spline(np.array([1, 2]), np.array([np.nan, 2]))
        assert result[0] == [None]  # Error case

    def test_detect_bankfull_simple_channel(self):
        """Should detect bankfull in simple V-shaped channel"""
        # Create simple V-channel
        points = [(0, 10), (5, 2), (10, 10)]

        left, right, min_elev, bf_elev, n_chan, _, spar = detect_bankfull(
            points, n_steps=50, min_depth=0.2
        )

        assert n_chan == "1"  # Single channel
        assert left >= 0 and right <= 10  # Within bounds
        assert min_elev < bf_elev  # Bankfull above thalweg
```

**Effort:** 1-2 hours
**Value:** Catches most algorithm regressions

### Phase 2: Comprehensive Spline Tests (Research Quality)

Port valuable tests from `test_spline_python.py`:

```python
class TestCrossValidation:
    """Validate CV parameter selection"""

    def test_1se_rule_selection(self):
        """CV should use 1-SE rule for smoothing parameter"""
        # Test that we select smoothest model within 1 SE
        pass

    def test_handles_noisy_data(self):
        """Should smooth noisy data appropriately"""
        pass

class TestMaximaDetection:
    """Validate local maxima finding"""

    def test_multiple_peaks(self):
        """Should find all local maxima"""
        pass

    def test_flat_regions(self):
        """Should handle plateaus correctly"""
        pass
```

**Effort:** 4-6 hours (port + adapt existing tests)
**Value:** Research-grade validation, documents algorithm behavior

### Phase 3: Geometric Tests (Full Coverage)

Port tests from `test_bankfull_detection.py` with updated names:

```python
class TestGeometricHelpers:
    """Test geometric calculations"""

    def test_water_surface_width(self):
        """Test water_surface_width (formerly WTable)"""
        pass

    def test_hydraulic_depth_box(self):
        """Test hydraulic_depth_box (formerly hdepth)"""
        pass

    def test_calculate_hydraulic_outputs(self):
        """Test hydraulic calculations"""
        pass
```

**Effort:** 3-4 hours
**Value:** Ensures geometric math is correct

### Phase 4: Property-Based Testing (Advanced)

Use `hypothesis` for generative testing:

```python
from hypothesis import given, strategies as st

class TestRobustness:
    @given(
        points=st.lists(
            st.tuples(st.floats(0, 100), st.floats(0, 50)),
            min_size=4, max_size=1000
        )
    )
    def test_never_crashes(self, points):
        """Algorithm should never crash on valid inputs"""
        try:
            detect_bankfull(points)
        except Exception as e:
            # Document what inputs cause crashes
            pytest.fail(f"Crashed on input: {points[:5]}... Error: {e}")
```

**Effort:** 2-3 hours
**Value:** Finds edge cases you didn't think of

## Test Setup Commands

When you're ready to add tests:

```bash
# Install test dependencies
pip install pytest pytest-cov hypothesis

# Run tests
pytest

# With coverage
pytest --cov=HydXS --cov-report=html

# Run specific test
pytest tests/test_core.py::TestSplineCore::test_fit_spline_simple_parabola
```

## Recommendation

**For active research/development:**
- Start with **Phase 1** (2 hours) - gives basic safety net
- Add **Phase 2** selectively - test what you're changing
- Use **manual testing** via `process_cross_sections.py` for quick iteration

**Before merging to main or publishing:**
- Complete **Phase 2** - research code should be validated
- Consider **Phase 3** if geometric calculations are modified
- **Phase 4** is optional - nice for production code

## Notes

- The old tests are preserved in git history (commit `01c2e55`)
- Can resurrect specific tests as needed with: `git show 01c2e55:tests/test_spline_python.py`
- Current approach prioritizes **rapid iteration** over test coverage
- Tests can be added incrementally as the research matures
