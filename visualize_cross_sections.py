#!/usr/bin/env python3
"""
Visualize cross-sections with bankfull boundaries detected by HydXS.
"""

import sys
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# Import from installed HydXS package
from HydXS.BankFullDetection_NEW import mainFun

def visualize_cross_section(csv_file, output_dir=None):
    """Visualize a single cross-section with bankfull boundaries."""
    # Read the CSV file
    points = []
    with open(csv_file, 'r') as f:
        reader = csv.reader(f)
        header = next(reader)  # Skip header
        for row in reader:
            x = float(row[0])
            y = float(row[1])
            points.append((x, y))

    # Extract distances and elevations
    distances = np.array([p[0] for p in points])
    elevations = np.array([p[1] for p in points])

    print(f"\nProcessing: {csv_file.name}")
    print(f"  Points: {len(points)}")
    print(f"  Distance range: {distances.min():.2f} to {distances.max():.2f}")
    print(f"  Elevation range: {elevations.min():.2f} to {elevations.max():.2f}")

    # Run HydXS
    try:
        left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = mainFun(
            pointList=points,
            nVsteps=200,
            minVdep=0.2,
            allow_multichannel=False,
            create_plot=False
        )

        print(f"  Bankfull elevation: {bankfull_elev:.4f}")
        print(f"  Left bank: {left_dist:.4f}, Right bank: {right_dist:.4f}")
        print(f"  Channels: {n_channels}")

        # Create visualization
        fig, ax = plt.subplots(figsize=(14, 6))

        # Plot the cross-section profile
        ax.plot(distances, elevations, 'k-', linewidth=1.5, label='Cross-section profile')

        # Fill the area below bankfull
        # Create mask for area between left and right banks
        mask = (distances >= left_dist) & (distances <= right_dist)
        fill_distances = distances[mask]
        fill_elevations = elevations[mask]

        # Fill below bankfull elevation
        ax.fill_between(fill_distances, fill_elevations, bankfull_elev,
                        where=(fill_elevations <= bankfull_elev),
                        alpha=0.3, color='blue', label='Bankfull area')

        # Plot bankfull elevation line (only between banks)
        ax.hlines(bankfull_elev, left_dist, right_dist,
                 colors='blue', linestyles='--', linewidth=2,
                 label=f'Bankfull elevation ({bankfull_elev:.2f}m)')

        # Plot left and right bank boundaries
        ax.axvline(left_dist, color='red', linestyle='--', linewidth=2,
                  label=f'Left bank ({left_dist:.2f}m)')
        ax.axvline(right_dist, color='green', linestyle='--', linewidth=2,
                  label=f'Right bank ({right_dist:.2f}m)')

        # Mark the bank points on the profile
        # Find closest points to left and right banks
        left_idx = np.argmin(np.abs(distances - left_dist))
        right_idx = np.argmin(np.abs(distances - right_dist))

        ax.plot(distances[left_idx], elevations[left_idx], 'ro',
               markersize=10, markeredgecolor='darkred', markeredgewidth=2)
        ax.plot(distances[right_idx], elevations[right_idx], 'go',
               markersize=10, markeredgecolor='darkgreen', markeredgewidth=2)

        # Labels and formatting
        ax.set_xlabel('Distance (m)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Elevation (m)', fontsize=12, fontweight='bold')
        ax.set_title(f'{csv_file.stem}\n'
                    f'Bankfull Detection: {n_channels} channels, '
                    f'Width = {right_dist - left_dist:.2f}m',
                    fontsize=14, fontweight='bold')
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(True, alpha=0.3)

        # Set aspect ratio to emphasize vertical changes
        ax.set_aspect('auto')

        # Add statistics text box
        stats_text = (
            f'Statistics:\n'
            f'  Channel width: {right_dist - left_dist:.2f} m\n'
            f'  Min elevation: {elevations.min():.2f} m\n'
            f'  Max elevation: {elevations.max():.2f} m\n'
            f'  Smoothing (spar): {spar:.6f}'
        )
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               fontsize=9, verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        plt.tight_layout()

        # Save the figure
        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(exist_ok=True)
            output_file = output_dir / f'{csv_file.stem}_bankfull.png'
        else:
            output_file = csv_file.parent / f'{csv_file.stem}_bankfull.png'

        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"  Saved: {output_file}")

        plt.close()

        return True

    except Exception as e:
        print(f"  Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Visualize all cross-sections."""
    test_data_dir = Path(__file__).parent / "test_data"
    output_dir = Path(__file__).parent / "visualizations"

    # Find all cross-section CSV files
    cross_section_files = sorted(test_data_dir.glob("cross-section-*.csv"))

    print(f"Found {len(cross_section_files)} cross-section files")
    print(f"Output directory: {output_dir}")

    results = {}
    for csv_file in cross_section_files:
        success = visualize_cross_section(csv_file, output_dir)
        results[csv_file.name] = success

    # Summary
    print(f"\n{'='*70}")
    print("VISUALIZATION SUMMARY")
    print(f"{'='*70}")
    successful = sum(1 for s in results.values() if s)
    failed = len(results) - successful

    for filename, success in results.items():
        status = "✓" if success else "✗"
        print(f"{status} {filename}")

    print(f"\nTotal: {len(results)} | Success: {successful} | Failed: {failed}")
    print(f"\nPlots saved to: {output_dir}/")

if __name__ == "__main__":
    main()
