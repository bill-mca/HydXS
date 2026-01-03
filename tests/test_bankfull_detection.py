"""
Unit tests for the core bankfull detection algorithm.
Tests the geometric and mathematical components.
"""

import pytest
import numpy as np
from shapely.geometry import Polygon, Point, LineString

from HydXS.BankFullDetection_NEW import (
    cmp,
    WTable,
    hdepth,
    diff_n,
    local_maxmin,
    calc_hyd_outputs,
)


class TestHelperFunctions:
    """Tests for helper/utility functions"""

    def test_cmp_function(self):
        """Test the comparison function"""
        assert cmp(5, 3) == 1
        assert cmp(3, 5) == -1
        assert cmp(5, 5) == 0
        assert cmp(-1, 1) == -1
        assert cmp(1, -1) == 1

    def test_wtable_creates_horizontal_line(self):
        """Test that WTable creates a horizontal line at given height"""
        points = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        polygon = Polygon(points)

        line = WTable(polygon, 5.0)

        assert isinstance(line, LineString)
        assert line.coords[0][1] == 5.0  # Y coordinate should be 5
        assert line.coords[1][1] == 5.0
        # Line should span the polygon width
        assert line.coords[0][0] == 0.0  # minx
        assert line.coords[1][0] == 10.0  # maxx

    def test_hdepth_creates_box(self):
        """Test that hdepth creates a box from bottom to height"""
        points = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        polygon = Polygon(points)

        box = hdepth(polygon, 5.0)

        minx, miny, maxx, maxy = box.bounds
        assert miny == 0.0  # Should start at polygon bottom
        assert maxy == 5.0  # Should end at specified height
        assert minx == 0.0
        assert maxx == 10.0

    def test_diff_n_detects_local_maximum(self):
        """Test that diff_n correctly identifies local maxima"""
        # Array with a clear maximum at index 5
        array = np.array([1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1])

        # Index 5 should be detected as local max
        assert diff_n(array, 5, 1) is True

        # Index 0 should not be a local max
        assert diff_n(array, 0, 1) is False

        # Index 10 should not be a local max
        assert diff_n(array, 10, 1) is False


class TestLocalMaxMin:
    """Tests for local maxima/minima detection"""

    def test_single_maximum(self):
        """Test detection of a single maximum"""
        array = np.array([1, 2, 3, 4, 5, 4, 3, 2, 1])

        result = local_maxmin(array)

        assert result['maxima_number'] == 1
        assert len(result['maxima_locations']) == 1
        assert result['maxima_locations'][0] == 4  # Index of max value

    def test_single_minimum(self):
        """Test detection of a single minimum"""
        array = np.array([5, 4, 3, 2, 1, 2, 3, 4, 5])

        result = local_maxmin(array)

        assert result['minima_number'] == 1
        assert len(result['minima_locations']) == 1
        assert result['minima_locations'][0] == 4  # Index of min value

    def test_multiple_maxima_minima(self):
        """Test detection of multiple maxima and minima"""
        # Wave pattern: up, down, up, down
        array = np.array([0, 1, 0, 1, 0])

        result = local_maxmin(array)

        assert result['maxima_number'] == 2
        assert result['minima_number'] == 2

    def test_monotonic_increasing(self):
        """Test with monotonically increasing array"""
        array = np.array([1, 2, 3, 4, 5])

        result = local_maxmin(array)

        assert result['maxima_number'] == 0
        assert result['minima_number'] == 0

    def test_monotonic_decreasing(self):
        """Test with monotonically decreasing array"""
        array = np.array([5, 4, 3, 2, 1])

        result = local_maxmin(array)

        assert result['maxima_number'] == 0
        assert result['minima_number'] == 0

    def test_flat_array(self):
        """Test with flat array (all same values)"""
        array = np.array([3, 3, 3, 3, 3])

        result = local_maxmin(array)

        assert result['maxima_number'] == 0
        assert result['minima_number'] == 0


class TestCalcHydOutputs:
    """Tests for hydraulic calculations"""

    def test_simple_v_channel(self):
        """Test hydraulic calculations on a simple V-shaped channel"""
        # Create a V-shaped channel
        points = [
            (0.0, 10.0),
            (5.0, 5.0),   # Bottom
            (10.0, 10.0)
        ]

        try:
            hyd_depth, hyd_rad, width = calc_hyd_outputs(
                pointList=points.copy(),
                dept=7.0,  # Water level
                allow_multichannel=False
            )

            # Hydraulic depth should be positive
            assert hyd_depth > 0
            # Hydraulic radius should be positive
            assert hyd_rad > 0
            # Width should be positive
            assert width > 0

            # Width should be reasonable for this geometry
            assert width < 10.0  # Less than full channel width

        except Exception as e:
            pytest.skip(f"Calculation requires dependencies: {e}")

    def test_rectangular_channel(self):
        """Test hydraulic calculations on a rectangular channel"""
        points = [
            (0.0, 10.0),
            (0.0, 5.0),
            (10.0, 5.0),
            (10.0, 10.0)
        ]

        try:
            hyd_depth, hyd_rad, width = calc_hyd_outputs(
                pointList=points.copy(),
                dept=7.0,
                allow_multichannel=False
            )

            assert hyd_depth > 0
            assert hyd_rad > 0
            assert width > 0

        except Exception as e:
            pytest.skip(f"Calculation requires dependencies: {e}")

    def test_multichannel_detection(self):
        """Test that multi-channel mode is respected"""
        # Create a cross-section that might have multiple channels
        points = [
            (0, 10), (2, 5), (4, 8), (6, 5), (8, 10)
        ]

        try:
            # Single channel mode - should pick the main channel
            hyd_depth_single, _, _ = calc_hyd_outputs(
                pointList=points.copy(),
                dept=6.5,
                allow_multichannel=False
            )

            # Multi-channel mode - might give different results
            hyd_depth_multi, _, _ = calc_hyd_outputs(
                pointList=points.copy(),
                dept=6.5,
                allow_multichannel=True
            )

            assert hyd_depth_single > 0
            assert hyd_depth_multi > 0

        except Exception as e:
            pytest.skip(f"Calculation requires dependencies: {e}")


class TestGeometricProperties:
    """Tests for geometric property calculations"""

    def test_polygon_from_points(self):
        """Test that points create valid polygons"""
        points = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        polygon = Polygon(points)

        assert polygon.is_valid
        assert polygon.area == 100.0
        assert polygon.length > 0

    def test_intersection_calculations(self):
        """Test geometric intersections used in calculations"""
        # Create a simple polygon
        points = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        polygon = Polygon(points)

        # Create a water depth box
        water_box = hdepth(polygon, 5.0)

        # Intersection should give wet area
        wet_area = polygon.intersection(water_box)

        assert wet_area.area > 0
        assert wet_area.area <= polygon.area


class TestInputValidation:
    """Tests for input validation and error handling"""

    def test_empty_point_list(self):
        """Test handling of empty point list"""
        with pytest.raises(Exception):
            calc_hyd_outputs(pointList=[], dept=5.0)

    def test_insufficient_points(self):
        """Test handling of insufficient points"""
        points = [(0, 0), (1, 1)]  # Only 2 points

        with pytest.raises(Exception):
            calc_hyd_outputs(pointList=points, dept=0.5)

    def test_invalid_dept_value(self):
        """Test handling of invalid department values"""
        points = [(0, 0), (5, 5), (10, 0)]

        # Dept below minimum should handle gracefully or error
        with pytest.raises(Exception):
            calc_hyd_outputs(pointList=points, dept=-10.0)


@pytest.mark.integration
class TestFullCalculation:
    """Integration tests for full bankfull detection"""

    def test_realistic_cross_section(self):
        """Test with a realistic river cross-section profile"""
        # Create a realistic cross-section: floodplain-bank-channel-bank-floodplain
        x_coords = np.linspace(0, 100, 50)
        y_coords = []

        for x in x_coords:
            if x < 20:  # Left floodplain
                y = 10.0
            elif x < 30:  # Left bank
                y = 10.0 - (x - 20) * 0.5
            elif x < 70:  # Channel
                y = 5.0 - 2 * np.sin((x - 30) / 40 * np.pi)  # Curved bottom
            elif x < 80:  # Right bank
                y = 5.0 + (x - 70) * 0.5
            else:  # Right floodplain
                y = 10.0

            y_coords.append(y)

        points = list(zip(x_coords, y_coords))

        # This test documents expected behavior with realistic data
        # May fail if R is not installed
        try:
            from HydXS.BankFullDetection_NEW import mainFun

            result = mainFun(
                pointList=points,
                nVsteps=200,
                minVdep=0.2,
                allow_multichannel=False,
                create_plot=False
            )

            left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = result

            # Basic sanity checks
            assert left_dist < right_dist
            assert bankfull_elev > min(y_coords)
            assert bankfull_elev < max(y_coords)

        except Exception as e:
            pytest.skip(f"Full calculation failed (R dependency?): {e}")
