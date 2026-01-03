# HydXS Tests

This directory contains comprehensive tests for HydXS.

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_simple_interface.py

# Run specific test
pytest tests/test_simple_interface.py::TestReadCrossSectionCSV::test_read_simple_csv_with_header

# Run only fast tests (skip integration tests)
pytest -m "not integration"
```

## Test Organization

- `test_simple_interface.py` - Tests for the new simplified UNIX-style interface
- `test_bankfull_detection.py` - Unit tests for core bankfull detection algorithm
- `integration_tests/` - Integration tests for the full pipeline

## Notes

Many tests may fail if R and rpy2 are not properly installed, as the core algorithm depends on R for spline smoothing. Tests are designed to:

1. Document expected behavior
2. Skip gracefully when dependencies are missing
3. Provide useful error messages

Even if tests fail due to missing R, they demonstrate what the code should do and will pass once dependencies are installed.

## Test Data

Test data files are located in `test_data/` directory and contain real cross-section measurements from QGIS.
