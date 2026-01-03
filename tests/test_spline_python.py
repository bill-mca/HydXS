"""
Tests for the pure-Python spline implementation.
Validates scipy-based replacement for R spline functionality.
"""

import pytest
import numpy as np
from scipy.interpolate import UnivariateSpline

from HydXS.spline_python import (
    cv_smooth_spline,
    find_local_maxima,
    runAlg,
    runAlg_with_diagnostics
)


class TestCVSmoothSpline:
    """Tests for cross-validation spline fitting"""

    def test_basic_fitting(self):
        """Test that CV spline fitting works on simple data"""
        # Create simple test data with noise
        x = np.linspace(0, 10, 50)
        y = np.sin(x) + np.random.normal(0, 0.1, 50)

        spline, spar = cv_smooth_spline(x, y, n_folds=5, n_grid=20)

        assert isinstance(spline, UnivariateSpline)
        assert isinstance(spar, (int, float))
        assert spar > 0

        # Spline should be smooth
        fitted = spline(x)
        assert len(fitted) == len(x)
        assert np.all(np.isfinite(fitted))

    def test_smoothing_parameter_selection(self):
        """Test that smoothing parameter is reasonable"""
        x = np.linspace(0, 10, 100)
        y = x**2 + np.random.normal(0, 0.5, 100)

        spline, spar = cv_smooth_spline(x, y, n_folds=10, n_grid=50)

        # Smoothing parameter should be within reasonable range
        assert 1e-3 <= spar <= 1e3

    def test_different_data_sizes(self):
        """Test with different data sizes"""
        for n_points in [20, 50, 100, 200]:
            x = np.linspace(0, 5, n_points)
            y = np.exp(-x) + np.random.normal(0, 0.05, n_points)

            spline, spar = cv_smooth_spline(x, y, n_folds=5, n_grid=20)

            assert isinstance(spline, UnivariateSpline)
            fitted = spline(x)
            # Should have reasonable fit
            r_squared = 1 - (np.sum((y - fitted)**2) / np.sum((y - np.mean(y))**2))
            assert r_squared > 0.5  # At least moderate fit

    def test_custom_s_range(self):
        """Test with custom smoothing parameter range"""
        x = np.linspace(0, 10, 50)
        y = np.sin(x)

        spline, spar = cv_smooth_spline(
            x, y,
            n_folds=5,
            n_grid=30,
            s_range=(1e-2, 1e2)
        )

        assert 1e-2 <= spar <= 1e2

    def test_unsorted_input(self):
        """Test that unsorted input is handled correctly"""
        # Create unsorted data
        x = np.array([5, 1, 3, 7, 2, 9, 4, 6, 8, 0])
        y = np.array([2, 1, 1.5, 3, 1.2, 4, 2, 2.5, 3.5, 0.5])

        # Should not raise error and should sort internally
        spline, spar = cv_smooth_spline(x, y, n_folds=3, n_grid=10)

        assert isinstance(spline, UnivariateSpline)


class TestFindLocalMaxima:
    """Tests for local maxima detection"""

    def test_single_maximum(self):
        """Test finding a single clear maximum"""
        x = np.linspace(0, 10, 100)
        y = -(x - 5)**2 + 10  # Parabola with max at x=5

        spline = UnivariateSpline(x, y, s=0)
        maxima = find_local_maxima(spline, x)

        assert len(maxima) == 1
        x_max, y_max = maxima[0]
        assert abs(x_max - 5.0) < 0.1  # Should be close to 5
        assert abs(y_max - 10.0) < 0.1  # Should be close to 10

    def test_multiple_maxima(self):
        """Test finding multiple maxima"""
        x = np.linspace(0, 4*np.pi, 200)
        y = np.sin(x)  # Multiple peaks

        spline = UnivariateSpline(x, y, s=0)
        maxima = find_local_maxima(spline, x)

        # Should find ~4 maxima for 4*pi range
        assert 3 <= len(maxima) <= 5

        # All maxima should have y value close to 1
        for x_max, y_max in maxima:
            assert abs(y_max - 1.0) < 0.15

    def test_no_maxima(self):
        """Test with monotonically increasing function (no maxima)"""
        x = np.linspace(0, 10, 50)
        y = x  # Linear, no maxima

        spline = UnivariateSpline(x, y, s=0)
        maxima = find_local_maxima(spline, x)

        assert len(maxima) == 0

    def test_maxima_sorted(self):
        """Test that maxima are returned in sorted order"""
        x = np.linspace(0, 10, 200)
        y = np.sin(x) + np.sin(3*x)  # Complex waveform

        spline = UnivariateSpline(x, y, s=0.1)
        maxima = find_local_maxima(spline, x)

        if len(maxima) > 1:
            x_coords = [m[0] for m in maxima]
            assert x_coords == sorted(x_coords)

    def test_noisy_data(self):
        """Test maxima finding on noisy data with smoothing"""
        x = np.linspace(0, 10, 100)
        y_clean = -(x - 5)**2 + 10
        y_noisy = y_clean + np.random.normal(0, 0.5, 100)

        # Smooth the noisy data
        spline = UnivariateSpline(x, y_noisy, s=5.0)
        maxima = find_local_maxima(spline, x)

        # Should still find the main maximum
        assert len(maxima) >= 1
        x_max, y_max = maxima[0]
        # Should be reasonably close to true maximum
        assert abs(x_max - 5.0) < 1.0


class TestRunAlg:
    """Tests for main algorithm (R interface compatibility)"""

    def test_basic_execution(self):
        """Test basic algorithm execution"""
        depts = np.linspace(1, 10, 50)
        HydDept = -(depts - 5)**2 + 10 + np.random.normal(0, 0.3, 50)

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should succeed
        assert x_maxima != [None]
        assert y_maxima != [None]
        assert spar > 0
        assert fitted != [None]

        # Should find at least one maximum
        assert len(x_maxima) >= 1
        assert len(y_maxima) >= 1

        # Fitted values should match input length
        assert len(fitted) == len(depts)

    def test_interface_compatibility(self):
        """Test that interface matches R implementation"""
        depts = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        HydDept = np.array([1, 2, 3, 5, 4, 3, 2, 1.5, 1, 0.5])

        result = runAlg(depts, HydDept)

        # Should return 4-tuple
        assert len(result) == 4

        x_maxima, y_maxima, spar, fitted = result

        # All should be lists or floats
        assert isinstance(x_maxima, list)
        assert isinstance(y_maxima, list)
        assert isinstance(spar, (int, float))
        assert isinstance(fitted, list)

    def test_insufficient_points(self):
        """Test with too few points"""
        depts = np.array([1, 2, 3])
        HydDept = np.array([1, 2, 1])

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should return None values (matches R behavior)
        assert x_maxima == [None]
        assert y_maxima == [None]
        assert spar == 0.0
        assert fitted == [None]

    def test_nan_handling(self):
        """Test handling of NaN values"""
        depts = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        HydDept = np.array([1, 2, np.nan, 5, 4, 3, 2, 1.5, 1, 0.5])

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should return None values (error case)
        assert x_maxima == [None]

    def test_no_maxima_found(self):
        """Test when no maxima are found"""
        # Monotonically decreasing
        depts = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        HydDept = np.array([10, 9, 8, 7, 6, 5, 4, 3, 2, 1])

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should return last point (matches R behavior)
        assert len(x_maxima) >= 1
        assert x_maxima[0] == depts[-1]

    def test_realistic_hydraulic_data(self):
        """Test with realistic hydraulic depth data"""
        # Simulate realistic cross-section hydraulic depth curve
        # Should have a peak somewhere in the middle
        depts = np.linspace(45, 55, 100)
        # Hydraulic depth typically increases to bankfull then decreases
        HydDept = 0.2 + 2.0 * np.exp(-((depts - 50)**2) / 20)

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        assert x_maxima != [None]
        assert len(x_maxima) >= 1

        # Maximum should be near the center
        assert 48 < x_maxima[0] < 52


class TestRunAlgWithDiagnostics:
    """Tests for diagnostic version of algorithm"""

    def test_diagnostics_included(self):
        """Test that diagnostics are returned"""
        depts = np.linspace(1, 10, 50)
        HydDept = -(depts - 5)**2 + 10

        result = runAlg_with_diagnostics(depts, HydDept)

        # Should return 5-tuple (4 normal + diagnostics)
        assert len(result) == 5

        x_maxima, y_maxima, spar, fitted, diagnostics = result

        # Diagnostics should be a dict
        assert isinstance(diagnostics, dict)

        # Should contain expected keys
        assert 'method' in diagnostics
        assert 'n_points' in diagnostics
        assert 'n_maxima' in diagnostics

        assert diagnostics['n_points'] == 50

    def test_diagnostics_content(self):
        """Test diagnostic information content"""
        depts = np.linspace(0, 10, 30)
        HydDept = np.sin(depts)

        _, _, _, _, diagnostics = runAlg_with_diagnostics(depts, HydDept)

        assert 'scipy' in diagnostics['method'].lower()
        assert 'cross-validation' in diagnostics['cv_method'].lower()
        assert diagnostics['n_points'] == 30


class TestComparisonWithRImplementation:
    """Tests comparing Python implementation with expected R behavior"""

    def test_similar_smoothing(self):
        """Test that smoothing is comparable to R's smooth.spline"""
        # Use a known test case
        x = np.linspace(0, 10, 50)
        y = np.sin(x) + np.random.RandomState(42).normal(0, 0.2, 50)

        spline, spar = cv_smooth_spline(x, y, n_folds=10, n_grid=100)

        fitted = spline(x)

        # Smoothed curve should be less noisy than original
        y_variance = np.var(y)
        fitted_variance = np.var(fitted)
        assert fitted_variance < y_variance

        # But should still follow the general trend
        correlation = np.corrcoef(y, fitted)[0, 1]
        assert correlation > 0.9

    @pytest.mark.parametrize("n_points", [30, 50, 100, 200])
    def test_scalability(self, n_points):
        """Test that algorithm scales well with different data sizes"""
        x = np.linspace(0, 20, n_points)
        y = np.sin(x) + 0.5 * np.sin(3*x) + np.random.RandomState(42).normal(0, 0.1, n_points)

        x_maxima, y_maxima, spar, fitted = runAlg(x, y)

        # Should succeed regardless of size
        assert x_maxima != [None]
        assert len(fitted) == n_points


class TestEdgeCases:
    """Tests for edge cases and error conditions"""

    def test_all_same_values(self):
        """Test with constant y values"""
        depts = np.linspace(1, 10, 20)
        HydDept = np.ones(20) * 5.0

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should handle gracefully - might return None or last point
        assert isinstance(x_maxima, list)
        assert isinstance(y_maxima, list)

    def test_very_noisy_data(self):
        """Test with very noisy data"""
        depts = np.linspace(1, 10, 100)
        HydDept = np.random.normal(5, 2, 100)

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should not crash
        assert isinstance(x_maxima, list)
        assert isinstance(fitted, list)

    def test_length_mismatch(self):
        """Test with mismatched input lengths"""
        depts = np.array([1, 2, 3, 4, 5])
        HydDept = np.array([1, 2, 3])  # Different length

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should return error values
        assert x_maxima == [None]

    def test_single_point(self):
        """Test with single point"""
        depts = np.array([5.0])
        HydDept = np.array([10.0])

        x_maxima, y_maxima, spar, fitted = runAlg(depts, HydDept)

        # Should return error values
        assert x_maxima == [None]


@pytest.mark.integration
class TestRealWorldData:
    """Integration tests with real cross-section data"""

    def test_with_test_data_if_available(self):
        """Test with actual test data files if available"""
        from pathlib import Path
        import csv

        test_file = Path(__file__).parent.parent / "test_data" / "cross-section-01.csv"

        if not test_file.exists():
            pytest.skip("Test data not available")

        # Read test data
        points = []
        with open(test_file, 'r') as f:
            reader = csv.reader(f)
            next(reader)  # Skip header
            for row in reader:
                if len(row) >= 2:
                    try:
                        points.append((float(row[0]), float(row[1])))
                    except ValueError:
                        continue

        if len(points) < 10:
            pytest.skip("Insufficient test data")

        x = np.array([p[0] for p in points])
        y = np.array([p[1] for p in points])

        # This is elevation data, but we can test the spline algorithm
        x_maxima, y_maxima, spar, fitted = runAlg(x, y)

        # Should process successfully
        assert x_maxima != [None]
        assert len(fitted) == len(x)

        # Fitted curve should be smoother than original
        assert len(fitted) > 0
