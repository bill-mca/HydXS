#!/usr/bin/env python3
"""
Minimal HydXS - Process and visualize river cross-sections.

This script reads cross-section CSV files, detects bankfull boundaries,
and generates visualizations. Uses pure Python (scipy) for spline interpolation.

Usage:
    python process_cross_sections.py

Input: test_data/cross-section-*.csv
Output: visualizations/cross-section-*_bankfull.png
"""

import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from HydXS import detect_bankfull


def process_and_visualize(csv_file, output_dir):
    """Process a cross-section and generate visualization."""
    # Read CSV data
    points = []
    with open(csv_file, 'r') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header
        for row in reader:
            points.append((float(row[0]), float(row[1])))

    # Extract arrays for plotting
    distances = np.array([p[0] for p in points])
    elevations = np.array([p[1] for p in points])

    print(f"\n{'='*70}")
    print(f"Processing: {csv_file.name}")
    print(f"{'='*70}")
    print(f"  Points: {len(points)}")
    print(f"  Distance range: {distances.min():.2f} to {distances.max():.2f} m")
    print(f"  Elevation range: {elevations.min():.2f} to {elevations.max():.2f} m")

    try:
        # Detect bankfull boundaries
        left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = detect_bankfull(
            points=points,
            n_steps=200,
            min_depth=0.2,
            allow_multichannel=False,
            create_plot=False
        )

        print(f"  Bankfull: {bankfull_elev:.2f} m")
        print(f"  Banks: {left_dist:.2f} m to {right_dist:.2f} m (width: {right_dist - left_dist:.2f} m)")
        print(f"  Channels: {n_channels}")

        # Create visualization
        fig, ax = plt.subplots(figsize=(14, 6))

        # Plot cross-section profile
        ax.plot(distances, elevations, 'k-', linewidth=1.5, label='Cross-section')

        # Fill bankfull area
        mask = (distances >= left_dist) & (distances <= right_dist)
        ax.fill_between(
            distances[mask],
            elevations[mask],
            bankfull_elev,
            where=(elevations[mask] <= bankfull_elev),
            alpha=0.3,
            color='blue',
            label='Bankfull area'
        )

        # Mark bankfull elevation
        ax.hlines(
            bankfull_elev, left_dist, right_dist,
            colors='blue', linestyles='--', linewidth=2,
            label=f'Bankfull elevation ({bankfull_elev:.2f}m)'
        )

        # Mark bank boundaries
        ax.axvline(left_dist, color='red', linestyle='--', linewidth=2,
                  label=f'Left bank ({left_dist:.2f}m)')
        ax.axvline(right_dist, color='green', linestyle='--', linewidth=2,
                  label=f'Right bank ({right_dist:.2f}m)')

        # Mark bank points
        left_idx = np.argmin(np.abs(distances - left_dist))
        right_idx = np.argmin(np.abs(distances - right_dist))
        ax.plot(distances[left_idx], elevations[left_idx], 'ro',
               markersize=10, markeredgecolor='darkred', markeredgewidth=2)
        ax.plot(distances[right_idx], elevations[right_idx], 'go',
               markersize=10, markeredgecolor='darkgreen', markeredgewidth=2)

        # Labels and formatting
        ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Elevation (m)', fontsize=12, fontweight='bold')
        ax.set_title(
            f'{csv_file.stem}\n'
            f'Bankfull Detection: {n_channels} channels, Width = {right_dist - left_dist:.2f}m',
            fontsize=14, fontweight='bold'
        )
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(True, alpha=0.3)

        # Statistics box
        stats = (
            f'Statistics:\n'
            f'  Channel width: {right_dist - left_dist:.2f} m\n'
            f'  Min elevation: {elevations.min():.2f} m\n'
            f'  Max elevation: {elevations.max():.2f} m\n'
            f'  Smoothing (spar): {spar:.6f}'
        )
        ax.text(
            0.02, 0.98, stats, transform=ax.transAxes,
            fontsize=9, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5)
        )

        plt.tight_layout()

        # Save figure
        output_file = output_dir / f'{csv_file.stem}_bankfull.png'
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"  Saved: {output_file}")
        plt.close()

        return True

    except Exception as e:
        print(f"  ERROR: {str(e)}")
        return False


def main():
    """Main entry point."""
    # Setup paths
    project_dir = Path(__file__).parent
    test_data_dir = project_dir / "test_data"
    output_dir = project_dir / "visualizations"
    output_dir.mkdir(exist_ok=True)

    # Find cross-section files
    cross_sections = sorted(test_data_dir.glob("cross-section-*.csv"))

    print("=" * 70)
    print("MINIMAL HydXS - BANKFULL DETECTION")
    print("=" * 70)
    print(f"Found {len(cross_sections)} cross-section files")
    print(f"Output: {output_dir}/")

    # Process each cross-section
    results = {}
    for csv_file in cross_sections:
        results[csv_file.name] = process_and_visualize(csv_file, output_dir)

    # Summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    successful = sum(1 for v in results.values() if v)

    for filename, success in results.items():
        status = "✓" if success else "✗"
        print(f"{status} {filename}")

    print(f"\nTotal: {len(results)} | Success: {successful} | Failed: {len(results) - successful}")
    print(f"\nVisualization complete! Check {output_dir}/ for results.")


if __name__ == "__main__":
    main()
