#!/usr/bin/env python3
"""
Batch process transect data from streamology dump.

Processes TR_ID_*.csv files with format:
    TR_ID, distance, x, y, elev1

Generates bankfull detection visualizations for each transect.

Usage:
    python batch_process_transects.py <input_dir> <output_dir>

Example:
    python batch_process_transects.py /media/bilby/Seagate500/dharama/004-Streamology/dump ./output
"""

import csv
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from HydXS import detect_bankfull


def read_transect_csv(csv_file):
    """
    Read transect data from CSV file.

    Expected columns: TR_ID, distance, x, y, elev1
    Returns: list of (distance, elevation) tuples
    Skips rows with missing data.
    """
    points = []
    skipped_rows = 0
    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            try:
                # Skip rows with empty distance or elevation
                if not row['distance'].strip() or not row['elev1'].strip():
                    skipped_rows += 1
                    continue

                distance = float(row['distance'])
                elevation = float(row['elev1'])
                points.append((distance, elevation))
            except (ValueError, KeyError) as e:
                skipped_rows += 1
                continue

    if skipped_rows > 0:
        print(f"  Skipped {skipped_rows} rows with missing/invalid data")

    return points


def process_and_visualize(csv_file, output_dir, transect_id):
    """Process a single transect and generate visualization."""
    try:
        # Read CSV data
        points = read_transect_csv(csv_file)

        if len(points) < 5:
            print(f"  SKIP: Too few points ({len(points)})")
            return 'skipped', 'Too few points'

        # Extract arrays for analysis
        distances = np.array([p[0] for p in points])
        elevations = np.array([p[1] for p in points])

        # Check for valid elevation range
        elev_range = elevations.max() - elevations.min()
        if elev_range < 0.1:
            print(f"  SKIP: Insufficient elevation variation ({elev_range:.3f}m)")
            return 'skipped', 'Flat profile'

        print(f"  Points: {len(points)}, Elevation range: {elev_range:.2f}m")

        # Detect bankfull boundaries
        left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = detect_bankfull(
            points=points,
            n_steps=200,
            min_depth=0.2,
            allow_multichannel=False,
            create_plot=False
        )

        width = right_dist - left_dist
        print(f"  Bankfull: {bankfull_elev:.2f}m, Width: {width:.2f}m, Channels: {n_channels}")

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
            f'Transect {transect_id}\n'
            f'Bankfull Detection: {n_channels} channels, Width = {width:.2f}m',
            fontsize=14, fontweight='bold'
        )
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(True, alpha=0.3)

        # Statistics box
        stats = (
            f'Statistics:\n'
            f'  Channel width: {width:.2f} m\n'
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
        output_file = output_dir / f'TR_ID_{transect_id}_bankfull.png'
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()

        return 'success', {
            'left_dist': left_dist,
            'right_dist': right_dist,
            'bankfull_elev': bankfull_elev,
            'width': width,
            'n_channels': n_channels,
            'spar': spar,
            'points': len(points)
        }

    except Exception as e:
        print(f"  ERROR: {str(e)}")
        return 'failed', str(e)


def main():
    """Main entry point for batch processing."""
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)

    input_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2])

    if not input_dir.exists():
        print(f"ERROR: Input directory not found: {input_dir}")
        sys.exit(1)

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Find all transect files
    transect_files = sorted(input_dir.glob("TR_ID_*.csv"))

    if not transect_files:
        print(f"ERROR: No TR_ID_*.csv files found in {input_dir}")
        sys.exit(1)

    print("=" * 70)
    print("BATCH HydXS - TRANSECT BANKFULL DETECTION")
    print("=" * 70)
    print(f"Input:  {input_dir}")
    print(f"Output: {output_dir}")
    print(f"Found {len(transect_files)} transect files")
    print()

    # Process each transect
    results = {}
    for i, csv_file in enumerate(transect_files, 1):
        # Extract transect ID from filename
        transect_id = csv_file.stem.replace('TR_ID_', '')

        print(f"[{i:3d}/{len(transect_files)}] Processing TR_ID_{transect_id}")

        status, data = process_and_visualize(csv_file, output_dir, transect_id)
        results[transect_id] = {'status': status, 'data': data}

    # Generate summary report
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    successful = sum(1 for r in results.values() if r['status'] == 'success')
    failed = sum(1 for r in results.values() if r['status'] == 'failed')
    skipped = sum(1 for r in results.values() if r['status'] == 'skipped')

    print(f"Total:      {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed:     {failed}")
    print(f"Skipped:    {skipped}")

    # Write detailed CSV report
    report_file = output_dir / 'processing_report.csv'
    with open(report_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            'transect_id', 'status', 'left_dist', 'right_dist',
            'bankfull_elev', 'width', 'n_channels', 'spar', 'n_points', 'notes'
        ])

        for transect_id, result in sorted(results.items(), key=lambda x: int(x[0])):
            status = result['status']
            if status == 'success':
                d = result['data']
                writer.writerow([
                    transect_id, status, f"{d['left_dist']:.2f}",
                    f"{d['right_dist']:.2f}", f"{d['bankfull_elev']:.2f}",
                    f"{d['width']:.2f}", d['n_channels'],
                    f"{d['spar']:.6f}", d['points'], ''
                ])
            else:
                writer.writerow([
                    transect_id, status, '', '', '', '', '', '', '', result['data']
                ])

    print(f"\nReport saved: {report_file}")
    print(f"Visualizations: {output_dir}/TR_ID_*_bankfull.png")
    print(f"\nBatch processing complete!")


if __name__ == "__main__":
    main()
