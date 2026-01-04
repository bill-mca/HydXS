#!/usr/bin/env python3
"""
Simple script to run HydXS on test cross-section files using Python splining.
"""

import sys
import csv
from pathlib import Path

# Import from installed HydXS package
from HydXS.BankFullDetection_NEW import mainFun

def run_cross_section(csv_file):
    """Run HydXS on a single cross-section CSV file."""
    print(f"\n{'='*70}")
    print(f"Processing: {csv_file}")
    print(f"{'='*70}")

    # Read the CSV file
    points = []
    with open(csv_file, 'r') as f:
        reader = csv.reader(f)
        header = next(reader)  # Skip header
        for row in reader:
            x = float(row[0])
            y = float(row[1])
            points.append((x, y))

    print(f"Loaded {len(points)} points")
    print(f"Distance range: {points[0][0]:.2f} to {points[-1][0]:.2f}")
    print(f"Elevation range: {min(p[1] for p in points):.2f} to {max(p[1] for p in points):.2f}")

    # Run HydXS with Python splining (no R)
    print("\nRunning HydXS with Python splining...")
    try:
        left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = mainFun(
            pointList=points,
            nVsteps=200,
            minVdep=0.2,
            allow_multichannel=False,
            create_plot=False
        )

        print("\n✓ SUCCESS!")
        print(f"  Left bank distance:    {left_dist:.4f}")
        print(f"  Right bank distance:   {right_dist:.4f}")
        print(f"  Bankfull elevation:    {bankfull_elev:.4f}")
        print(f"  Number of channels:    {n_channels}")
        print(f"  Smoothing parameter:   {spar:.6f}")

        # Check if we hit boundaries
        min_dist = points[0][0]
        max_dist = points[-1][0]
        hit_left = abs(left_dist - min_dist) < 0.01
        hit_right = abs(right_dist - max_dist) < 0.01

        if hit_left or hit_right:
            boundaries = []
            if hit_left:
                boundaries.append("LEFT")
            if hit_right:
                boundaries.append("RIGHT")
            print(f"  ⚠ WARNING: Hit {' and '.join(boundaries)} boundary!")

        return True

    except Exception as e:
        print(f"\n✗ FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run HydXS on all test cross-sections."""
    test_data_dir = Path(__file__).parent / "test_data"

    # Find all cross-section CSV files
    cross_section_files = sorted(test_data_dir.glob("cross-section-*.csv"))

    print(f"Found {len(cross_section_files)} cross-section files to process")

    results = {}
    for csv_file in cross_section_files:
        success = run_cross_section(csv_file)
        results[csv_file.name] = success

    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    successful = sum(1 for s in results.values() if s)
    failed = len(results) - successful

    for filename, success in results.items():
        status = "✓" if success else "✗"
        print(f"{status} {filename}")

    print(f"\nTotal: {len(results)} | Success: {successful} | Failed: {failed}")

if __name__ == "__main__":
    main()
