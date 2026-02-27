# Batch Processing Guide for HydXS

## Overview

The `batch_process_transects.py` script processes multiple river cross-section transects from CSV files and generates bankfull detection visualizations.

## Quick Start

```bash
python3 batch_process_transects.py <input_directory> <output_directory>
```

### Example

```bash
python3 batch_process_transects.py \
    /media/bilby/Seagate500/dharama/004-Streamology/dump \
    ./transect_results
```

## What It Does

1. Reads all `TR_ID_*.csv` files from the input directory
2. Extracts distance and elevation data from each transect
3. Runs HydXS bankfull detection algorithm
4. Generates a visualization PNG for each successful transect
5. Creates a CSV report with detailed results

## Input Format

CSV files should have these columns:
- **TR_ID**: Transect identifier
- **distance**: Distance along cross-section (meters)
- **x**: X coordinate (not used by algorithm)
- **y**: Y coordinate (not used by algorithm)
- **elev1**: Elevation (meters)

The script automatically handles:
- Missing or empty data values (skips those rows)
- Transects with insufficient valid points
- Flat profiles with minimal elevation variation

## Output Files

### Visualizations
Each successful transect generates a PNG file:
- Filename: `TR_ID_<id>_bankfull.png`
- Shows cross-section profile with detected bankfull boundaries
- Includes statistics: width, elevation range, smoothing parameter

### Processing Report
A CSV file `processing_report.csv` with columns:
- **transect_id**: Transect identifier
- **status**: success/skipped/failed
- **left_dist**: Left bank distance (m)
- **right_dist**: Right bank distance (m)
- **bankfull_elev**: Bankfull elevation (m)
- **width**: Channel width (m)
- **n_channels**: Number of channels detected
- **spar**: Smoothing parameter used
- **n_points**: Number of valid data points
- **notes**: Reason for skip/failure

## Test Run Results

From the test data directory with 656 transects:

- **395 successful** (60.2%) - visualizations created
- **261 skipped** (39.8%) - mostly due to insufficient data points
- **0 failed** - all files processed without errors

### Common Skip Reasons

1. **Too few points**: After filtering missing data, fewer than 5 valid points remain
2. **Flat profile**: Elevation variation less than 0.1m (insufficient for meaningful analysis)

## Performance

- Processing time: ~2 minutes for 656 transects (on typical hardware)
- Each visualization: ~115KB PNG file
- Total output for 395 transects: ~45MB

## Viewing Results

### Quick Browse
```bash
ls output_directory/*.png
```

### View Specific Transect
```bash
xdg-open output_directory/TR_ID_10_bankfull.png
```

### Check Summary Statistics
```bash
head -20 output_directory/processing_report.csv
```

### Count Successful Transects
```bash
grep ",success," output_directory/processing_report.csv | wc -l
```

### Find Widest Channel
```bash
grep ",success," output_directory/processing_report.csv | \
    sort -t, -k6 -n -r | head -5
```

## Algorithm Parameters

The script uses default HydXS parameters:
- **n_steps**: 200 (vertical steps for hydraulic depth calculation)
- **min_depth**: 0.2m (minimum hydraulic depth threshold)
- **allow_multichannel**: False (single-channel mode)

These can be modified in the script at `batch_process_transects.py:67-70`.

## Troubleshooting

### No transects found
Check that input directory contains `TR_ID_*.csv` files

### All transects skipped
- Check CSV column names match expected format
- Verify elevation data exists and has sufficient variation
- Check for minimum 5 valid data points per transect

### Memory issues with large datasets
Process in batches by creating subdirectories or filtering by TR_ID range

## Next Steps

After processing:

1. Review the `processing_report.csv` for data quality issues
2. Identify transects with unusual results (very wide/narrow channels)
3. Spot-check visualizations for algorithm accuracy
4. Filter results by number of channels detected
5. Analyze spatial patterns if transects have geographic ordering

## Support

For issues or questions about HydXS algorithm, see main README.md
