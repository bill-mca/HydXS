"""
Simplified interface for HydXS following UNIX principles.
Reads simple X,Y coordinate CSV files (or stdin) and outputs bankfull detection results.
No pandas required - uses simple numpy arrays.
"""

import sys
import csv
import numpy as np
from typing import List, Tuple, Optional, TextIO
from pathlib import Path

from .BankFullDetection_NEW import mainFun
from .logging_config import get_logger
from .exceptions import InputDataError, CalculationError, BoundaryHitError

logger = get_logger(__name__)


def read_cross_section_csv(input_source: Optional[str] = None) -> List[Tuple[float, float]]:
    """
    Read cross-section data from CSV file or stdin.

    Expected format: X,Y coordinates (with or without header)

    Args:
        input_source: Path to CSV file, or None to read from stdin

    Returns:
        List of (x, y) coordinate tuples

    Raises:
        InputDataError: If file cannot be read or contains invalid data
    """
    points = []
    source_name = input_source if input_source else "stdin"

    logger.debug(f"Reading cross-section data from {source_name}")

    try:
        if input_source is None:
            file_handle = sys.stdin
        else:
            file_handle = open(input_source, 'r')
    except IOError as e:
        logger.error(f"Failed to open input file: {e}")
        raise InputDataError(f"Cannot open file: {input_source}", {"error": str(e)})

    try:
        reader = csv.reader(file_handle)

        # Read first row to check if it's a header
        first_row = next(reader, None)
        if first_row is None:
            logger.warning("Input file is empty")
            return points

        # Check if first row is a header (contains non-numeric data)
        try:
            x = float(first_row[0])
            y = float(first_row[1])
            points.append((x, y))
            logger.debug("First row is data (no header)")
        except (ValueError, IndexError):
            # First row is a header, skip it
            logger.debug("First row is header, skipping")
            pass

        # Read remaining rows
        skipped_rows = 0
        for row_num, row in enumerate(reader, start=2):
            try:
                if len(row) >= 2:
                    x = float(row[0])
                    y = float(row[1])
                    points.append((x, y))
                else:
                    skipped_rows += 1
                    logger.debug(f"Row {row_num}: insufficient columns")
            except (ValueError, IndexError) as e:
                # Skip invalid rows
                skipped_rows += 1
                logger.debug(f"Row {row_num}: invalid data - {e}")
                continue

        if skipped_rows > 0:
            logger.info(f"Skipped {skipped_rows} invalid rows")

        logger.info(f"Successfully read {len(points)} data points from {source_name}")

    except Exception as e:
        logger.error(f"Error reading CSV: {e}")
        raise InputDataError(f"Failed to parse CSV data", {"error": str(e)})
    finally:
        if input_source is not None:
            file_handle.close()

    return points


def calculate_bankfull(
    points: List[Tuple[float, float]],
    nVsteps: int = 200,
    minVdep: float = 0.2,
    allow_multichannel: bool = False,
    maxrun: int = 3
) -> Optional[dict]:
    """
    Calculate bankfull boundaries for a cross-section.

    Args:
        points: List of (distance, elevation) tuples
        nVsteps: Number of vertical steps for hydraulic depth calculation
        minVdep: Minimum hydraulic depth for bankfull (meters)
        allow_multichannel: Whether to allow multi-channel detection
        maxrun: Maximum number of attempts if boundary is hit

    Returns:
        Dictionary with results:
        - left_distance: Left bank distance
        - right_distance: Right bank distance
        - bankfull_elevation: Bankfull elevation
        - n_channels: Number of channels detected
        - spar: Smoothing parameter used
        - success: Whether detection succeeded

    Raises:
        CalculationError: If calculation fails completely
    """
    logger.debug(f"Calculating bankfull for {len(points)} points")
    logger.debug(f"Parameters: nVsteps={nVsteps}, minVdep={minVdep}, "
                f"allow_multichannel={allow_multichannel}, maxrun={maxrun}")

    if len(points) < 3:
        error_msg = 'Insufficient points (need at least 3)'
        logger.error(error_msg)
        return {
            'success': False,
            'error': error_msg
        }

    # Sort points by x coordinate to ensure proper ordering
    points = sorted(points, key=lambda p: p[0])
    logger.debug(f"Points range: X=[{points[0][0]:.2f}, {points[-1][0]:.2f}], "
                f"Y=[{min(p[1] for p in points):.2f}, {max(p[1] for p in points):.2f}]")

    # Get min and max distances for boundary checking
    min_dist = points[0][0]
    max_dist = points[-1][0]

    attempts = 0
    last_error = None

    while attempts < maxrun:
        attempts += 1
        logger.debug(f"Attempt {attempts}/{maxrun}")

        try:
            left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = mainFun(
                pointList=points,
                nVsteps=nVsteps,
                minVdep=minVdep,
                allow_multichannel=allow_multichannel,
                create_plot=False
            )

            logger.debug(f"Result: left={left_dist:.2f}, right={right_dist:.2f}, "
                        f"bankfull={bankfull_elev:.2f}, channels={n_channels}")

            # Check if bankfull hit the boundaries
            if not allow_multichannel:
                hit_left = abs(left_dist - min_dist) < 0.01
                hit_right = abs(right_dist - max_dist) < 0.01

                if hit_left or hit_right:
                    boundary_info = []
                    if hit_left:
                        boundary_info.append("left")
                    if hit_right:
                        boundary_info.append("right")

                    logger.warning(f"Attempt {attempts}: Hit {' and '.join(boundary_info)} boundary")

                    if attempts < maxrun:
                        continue  # Try again
                    else:
                        error_msg = f'Bankfull detection hit {" and ".join(boundary_info)} boundary after {attempts} attempts'
                        logger.error(error_msg)
                        return {
                            'success': False,
                            'error': error_msg,
                            'left_distance': left_dist,
                            'right_distance': right_dist,
                            'bankfull_elevation': bankfull_elev,
                            'n_channels': n_channels,
                            'spar': spar
                        }

            logger.info(f"Successfully calculated bankfull on attempt {attempts}")
            return {
                'success': True,
                'left_distance': left_dist,
                'right_distance': right_dist,
                'bankfull_elevation': bankfull_elev,
                'n_channels': n_channels,
                'spar': spar,
                'attempts': attempts
            }

        except Exception as e:
            last_error = str(e)
            logger.warning(f"Attempt {attempts} failed: {e}")
            if attempts >= maxrun:
                error_msg = f'Calculation failed after {attempts} attempts: {last_error}'
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg,
                    'attempts': attempts
                }

    error_msg = f'Maximum attempts ({maxrun}) reached'
    logger.error(error_msg)
    return {
        'success': False,
        'error': error_msg
    }


def process_cross_section(
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
    nVsteps: int = 200,
    minVdep: float = 0.2,
    allow_multichannel: bool = False,
    maxrun: int = 3,
    verbose: bool = False
) -> int:
    """
    Process a cross-section file and output bankfull detection results.
    Follows UNIX principles: reads from file or stdin, writes to file or stdout.

    Args:
        input_file: Path to input CSV, or None to read from stdin
        output_file: Path to output file, or None to write to stdout
        nVsteps: Number of vertical steps
        minVdep: Minimum vertical depth (meters)
        allow_multichannel: Allow multi-channel detection
        maxrun: Maximum attempts
        verbose: Print verbose output to stderr

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        # Read input
        if verbose:
            source = input_file if input_file else "stdin"
            print(f"Reading cross-section from {source}...", file=sys.stderr)

        points = read_cross_section_csv(input_file)

        if len(points) == 0:
            print("Error: No valid data points found", file=sys.stderr)
            return 1

        if verbose:
            print(f"Loaded {len(points)} points", file=sys.stderr)
            print(f"Distance range: {points[0][0]:.2f} to {points[-1][0]:.2f}", file=sys.stderr)
            print(f"Elevation range: {min(p[1] for p in points):.2f} to {max(p[1] for p in points):.2f}", file=sys.stderr)

        # Calculate bankfull
        if verbose:
            print("Calculating bankfull boundaries...", file=sys.stderr)

        result = calculate_bankfull(
            points=points,
            nVsteps=nVsteps,
            minVdep=minVdep,
            allow_multichannel=allow_multichannel,
            maxrun=maxrun
        )

        # Prepare output
        if output_file:
            out_handle = open(output_file, 'w')
        else:
            out_handle = sys.stdout

        try:
            if result['success']:
                # Write CSV output
                writer = csv.writer(out_handle)
                writer.writerow(['metric', 'value'])
                writer.writerow(['success', 'true'])
                writer.writerow(['left_distance', f"{result['left_distance']:.4f}"])
                writer.writerow(['right_distance', f"{result['right_distance']:.4f}"])
                writer.writerow(['bankfull_elevation', f"{result['bankfull_elevation']:.4f}"])
                writer.writerow(['n_channels', result['n_channels']])
                writer.writerow(['spar', f"{result['spar']:.6f}"])

                if verbose:
                    print("\nSuccess!", file=sys.stderr)
                    print(f"  Left bank: {result['left_distance']:.4f}", file=sys.stderr)
                    print(f"  Right bank: {result['right_distance']:.4f}", file=sys.stderr)
                    print(f"  Bankfull elevation: {result['bankfull_elevation']:.4f}", file=sys.stderr)

                return 0
            else:
                # Write error output
                writer = csv.writer(out_handle)
                writer.writerow(['metric', 'value'])
                writer.writerow(['success', 'false'])
                writer.writerow(['error', result.get('error', 'Unknown error')])

                if verbose:
                    print(f"\nFailed: {result.get('error', 'Unknown error')}", file=sys.stderr)

                return 1
        finally:
            if output_file:
                out_handle.close()

    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    # Simple command-line interface
    import argparse

    parser = argparse.ArgumentParser(
        description='Detect bankfull boundaries from cross-section data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process a file
  python -m HydXS.simple_interface cross-section.csv

  # Read from stdin, write to stdout
  cat cross-section.csv | python -m HydXS.simple_interface

  # Process with custom parameters
  python -m HydXS.simple_interface input.csv -o output.csv --minVdep 0.3 -v
        """
    )

    parser.add_argument('input', nargs='?', default=None,
                       help='Input CSV file (default: read from stdin)')
    parser.add_argument('-o', '--output', default=None,
                       help='Output file (default: write to stdout)')
    parser.add_argument('--nVsteps', type=int, default=200,
                       help='Number of vertical steps (default: 200)')
    parser.add_argument('--minVdep', type=float, default=0.2,
                       help='Minimum vertical depth in meters (default: 0.2)')
    parser.add_argument('--allow-multichannel', action='store_true',
                       help='Allow multi-channel detection')
    parser.add_argument('--maxrun', type=int, default=3,
                       help='Maximum attempts (default: 3)')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Verbose output to stderr')

    args = parser.parse_args()

    exit_code = process_cross_section(
        input_file=args.input,
        output_file=args.output,
        nVsteps=args.nVsteps,
        minVdep=args.minVdep,
        allow_multichannel=args.allow_multichannel,
        maxrun=args.maxrun,
        verbose=args.verbose
    )

    sys.exit(exit_code)
