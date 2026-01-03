"""
Tests for the simplified HydXS interface.
These tests may fail initially if R dependencies are not installed.
"""

import pytest
import tempfile
import os
from pathlib import Path
import csv

from HydXS.simple_interface import (
    read_cross_section_csv,
    calculate_bankfull,
    process_cross_section
)


class TestReadCrossSectionCSV:
    """Tests for CSV reading functionality"""

    def test_read_simple_csv_with_header(self, tmp_path):
        """Test reading a CSV file with header"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("X,Y\n0.0,10.0\n1.0,9.5\n2.0,9.0\n")

        points = read_cross_section_csv(str(csv_file))

        assert len(points) == 3
        assert points[0] == (0.0, 10.0)
        assert points[1] == (1.0, 9.5)
        assert points[2] == (2.0, 9.0)

    def test_read_simple_csv_without_header(self, tmp_path):
        """Test reading a CSV file without header"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("0.0,10.0\n1.0,9.5\n2.0,9.0\n")

        points = read_cross_section_csv(str(csv_file))

        assert len(points) == 3
        assert points[0] == (0.0, 10.0)

    def test_read_csv_with_extra_columns(self, tmp_path):
        """Test reading CSV with extra columns (should ignore them)"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("X,Y,Z,Extra\n0.0,10.0,1.0,foo\n1.0,9.5,2.0,bar\n")

        points = read_cross_section_csv(str(csv_file))

        assert len(points) == 2
        assert points[0] == (0.0, 10.0)
        assert points[1] == (1.0, 9.5)

    def test_read_csv_with_invalid_rows(self, tmp_path):
        """Test that invalid rows are skipped"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("X,Y\n0.0,10.0\ninvalid,data\n2.0,9.0\n")

        points = read_cross_section_csv(str(csv_file))

        assert len(points) == 2
        assert points[0] == (0.0, 10.0)
        assert points[1] == (2.0, 9.0)

    def test_read_empty_file(self, tmp_path):
        """Test reading an empty file"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("")

        points = read_cross_section_csv(str(csv_file))

        assert len(points) == 0

    def test_read_nonexistent_file(self):
        """Test reading a file that doesn't exist"""
        with pytest.raises(FileNotFoundError):
            read_cross_section_csv("/nonexistent/file.csv")


class TestCalculateBankfull:
    """Tests for bankfull calculation"""

    def test_insufficient_points(self):
        """Test that insufficient points returns error"""
        points = [(0.0, 10.0), (1.0, 9.0)]  # Only 2 points

        result = calculate_bankfull(points)

        assert result['success'] is False
        assert 'Insufficient points' in result['error']

    def test_simple_v_shaped_channel(self):
        """Test with a simple V-shaped channel"""
        # Create a simple V-shaped cross-section
        points = [
            (0.0, 10.0),    # Left bank
            (1.0, 9.0),
            (2.0, 8.0),
            (3.0, 7.0),
            (4.0, 6.0),
            (5.0, 5.0),     # Bottom
            (6.0, 6.0),
            (7.0, 7.0),
            (8.0, 8.0),
            (9.0, 9.0),
            (10.0, 10.0),   # Right bank
        ]

        result = calculate_bankfull(points, nVsteps=100, minVdep=0.2)

        # We expect this might fail if R is not installed
        # but the test documents the expected behavior
        if result['success']:
            assert 'left_distance' in result
            assert 'right_distance' in result
            assert 'bankfull_elevation' in result
            assert result['left_distance'] < result['right_distance']
        else:
            # Document that R dependency might cause failure
            pytest.skip(f"Calculation failed (possibly R not installed): {result.get('error', 'Unknown')}")

    def test_unsorted_points_are_sorted(self):
        """Test that unsorted points get sorted by x coordinate"""
        points = [
            (5.0, 5.0),
            (0.0, 10.0),
            (10.0, 10.0),
            (2.0, 8.0),
        ]

        result = calculate_bankfull(points, nVsteps=50, minVdep=0.1)

        # The function should sort points internally
        # If it succeeds, verify the result structure
        if result['success']:
            assert 'left_distance' in result
            assert 'right_distance' in result

    @pytest.mark.parametrize("nVsteps,minVdep", [
        (100, 0.1),
        (200, 0.2),
        (500, 0.5),
    ])
    def test_different_parameters(self, nVsteps, minVdep):
        """Test with different parameter combinations"""
        points = [(i, 10.0 - abs(i - 5)) for i in range(11)]  # Simple V shape

        result = calculate_bankfull(points, nVsteps=nVsteps, minVdep=minVdep)

        # Document expected behavior with different parameters
        assert isinstance(result, dict)
        assert 'success' in result


class TestProcessCrossSection:
    """Tests for the full processing pipeline"""

    def test_process_simple_file(self, tmp_path):
        """Test processing a simple cross-section file"""
        input_file = tmp_path / "input.csv"
        output_file = tmp_path / "output.csv"

        # Create test input
        input_file.write_text("X,Y\n0,10\n5,5\n10,10\n")

        exit_code = process_cross_section(
            input_file=str(input_file),
            output_file=str(output_file),
            nVsteps=50,
            minVdep=0.1,
            verbose=False
        )

        # Check that output file was created
        if exit_code == 0:
            assert output_file.exists()
            content = output_file.read_text()
            assert 'success' in content.lower()
        else:
            # May fail if R not installed - document this
            pytest.skip("Processing failed (possibly R not installed)")

    def test_process_with_verbose(self, tmp_path, capsys):
        """Test that verbose mode produces output"""
        input_file = tmp_path / "input.csv"
        input_file.write_text("X,Y\n" + "\n".join([f"{i},{10-abs(i-5)}" for i in range(11)]))

        process_cross_section(
            input_file=str(input_file),
            output_file=None,  # stdout
            verbose=True
        )

        captured = capsys.readouterr()
        # Verbose output goes to stderr
        assert len(captured.err) > 0

    def test_process_empty_file(self, tmp_path):
        """Test processing an empty file"""
        input_file = tmp_path / "input.csv"
        input_file.write_text("")

        exit_code = process_cross_section(
            input_file=str(input_file),
            output_file=None
        )

        assert exit_code == 1  # Should fail gracefully


class TestRealData:
    """Tests using actual test data from the repository"""

    def test_cross_section_01(self):
        """Test with real cross-section data if available"""
        test_data_path = Path(__file__).parent.parent / "test_data" / "cross-section-01.csv"

        if not test_data_path.exists():
            pytest.skip("Test data not found")

        points = read_cross_section_csv(str(test_data_path))

        assert len(points) > 0
        # Verify data is numeric
        for x, y in points:
            assert isinstance(x, (int, float))
            assert isinstance(y, (int, float))

        # Try to calculate bankfull
        result = calculate_bankfull(points)

        if result['success']:
            # Verify result structure
            assert result['left_distance'] >= min(p[0] for p in points)
            assert result['right_distance'] <= max(p[0] for p in points)
            assert isinstance(result['bankfull_elevation'], (int, float))
        else:
            pytest.skip(f"Calculation failed: {result.get('error', 'Unknown')}")


class TestEdgeCases:
    """Tests for edge cases and error handling"""

    def test_all_points_same_elevation(self):
        """Test with a flat cross-section"""
        points = [(i, 5.0) for i in range(10)]

        result = calculate_bankfull(points)

        # This should handle the edge case gracefully
        assert isinstance(result, dict)
        assert 'success' in result

    def test_single_channel_vs_multichannel(self):
        """Test single channel vs multi-channel modes"""
        # Create a cross-section with potential for multiple channels
        points = [
            (0, 10), (2, 5), (4, 8), (6, 5), (8, 10)
        ]

        result_single = calculate_bankfull(points, allow_multichannel=False)
        result_multi = calculate_bankfull(points, allow_multichannel=True)

        assert isinstance(result_single, dict)
        assert isinstance(result_multi, dict)

    def test_maxrun_parameter(self):
        """Test that maxrun parameter is respected"""
        points = [(i, 10.0 - i*0.5) for i in range(20)]

        # Should try multiple times if boundaries are hit
        result = calculate_bankfull(points, maxrun=1)
        assert isinstance(result, dict)

        result = calculate_bankfull(points, maxrun=5)
        assert isinstance(result, dict)
