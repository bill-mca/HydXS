"""
Bankfull boundary detection for river cross-sections.

Based on DeRosa et al. 2018 hydraulic depth extrema via smoothing method.
This module identifies bankfull boundaries by analyzing hydraulic depth patterns
across different water levels in a cross-section.

Amendments from original DeRosa implementation by Russell-MDAP team (2021):
- Added error trapping for robustness
- Multi-channel detection with single-channel filtering
- Prevented boundary-hitting bankfull calculations
- Python-only implementation (no GIS dependency)
"""

from shapely.geometry import Polygon, box, LineString
import numpy as np
import os


# Spline implementation selection
# Pure-Python scipy implementation is default
# Set USE_R_SPLINE=1 environment variable to use R implementation
USE_R_SPLINE = os.environ.get('USE_R_SPLINE', '').lower() in ('1', 'true', 'yes')

if USE_R_SPLINE:
    print("Using R spline implementation (USE_R_SPLINE is set)")
    from .spline_withR_NEW import fit_spline
else:
    try:
        from .spline import fit_spline
        print("Using pure-Python spline implementation (scipy)")
    except ImportError as e:
        print(f"Python spline import failed ({e}), falling back to R implementation")
        try:
            from .spline_withR_NEW import fit_spline
        except ImportError as e2:
            raise ImportError(
                f"Neither Python nor R spline implementation available. "
                f"Python error: {e}, R error: {e2}"
            )


# Helper functions

def compare(a, b):
    """
    Compare two values and return sign of difference.

    Args:
        a: First value
        b: Second value

    Returns:
        1 if a > b, -1 if a < b, 0 if equal
    """
    return bool(a > b) - bool(a < b)


def water_surface_width(polygon, elevation):
    """
    Create a horizontal line at given elevation across polygon bounds.

    Args:
        polygon: Shapely polygon representing cross-section
        elevation: Water surface elevation

    Returns:
        LineString representing water surface at given elevation
    """
    min_x, min_y, max_x, max_y = polygon.bounds
    water_line = LineString([(min_x, elevation), (max_x, elevation)])
    return water_line


def hydraulic_depth_box(polygon, elevation):
    """
    Create bounding box from polygon base to given elevation.

    Args:
        polygon: Shapely polygon representing cross-section
        elevation: Top of water depth box

    Returns:
        Box geometry representing water volume up to elevation
    """
    min_x, min_y, max_x, max_y = polygon.bounds
    depth_box = box(min_x, min_y, max_x, elevation)
    return depth_box


def calculate_gradient_difference(values, max_index, distance):
    """
    Check if point is a local maximum by examining gradients.

    Args:
        values: Array of values to analyze
        max_index: Index of potential maximum
        distance: Distance to look left/right of maximum

    Returns:
        True if point is a valid local maximum
    """
    left_index = max(max_index - distance, 0)
    right_index = min(max_index + distance, len(values) - 1)
    left_gradient = values[max_index] - values[left_index]
    right_gradient = values[right_index] - values[max_index]

    # Valid maximum: positive slope on left, negative on right
    if (compare(left_gradient, 0) > 0 and
        compare(right_gradient, 0) < 0 and
        left_gradient != right_gradient):
        return True
    return False


def find_local_extrema(values):
    """
    Find local maxima and minima in value array.

    Args:
        values: Array of values to analyze

    Returns:
        Dictionary with extrema information:
        - maxima_number: Count of local maxima
        - minima_number: Count of local minima
        - maxima_locations: Indices of maxima
        - minima_locations: Indices of minima
        - maxima_ranks: Prominence ranks of maxima
    """
    gradients = np.diff(values)
    maxima_count = 0
    minima_count = 0
    maxima_indices = []
    minima_indices = []
    ranks = []

    for i, gradient in enumerate(gradients[:-1]):
        next_gradient = gradients[i + 1]

        # Check for maximum: positive to negative gradient change
        if (compare(gradient, 0) > 0 and
            compare(next_gradient, 0) < 0 and
            gradient != next_gradient):
            maxima_count += 1
            maxima_indices.append(i + 1)

            # Calculate prominence rank
            rank = 1
            while (calculate_gradient_difference(values, i + 1, rank) and
                   rank < len(values)):
                rank += 1
            ranks.append(rank)

        # Check for minimum: negative to positive gradient change
        if (compare(gradient, 0) < 0 and
            compare(next_gradient, 0) > 0 and
            gradient != next_gradient):
            minima_count += 1
            minima_indices.append(i + 1)

    return {
        "maxima_number": maxima_count,
        "minima_number": minima_count,
        "maxima_locations": maxima_indices,
        "minima_locations": minima_indices,
        "maxima_ranks": ranks,
    }


def calculate_hydraulic_outputs(points, depth, allow_multichannel=False):
    """
    Calculate hydraulic parameters for a cross-section at given depth.

    Args:
        points: List of (x, y) tuples defining cross-section
        depth: Water depth to analyze
        allow_multichannel: If False, only analyze main channel

    Returns:
        Tuple of (hydraulic_depth, hydraulic_radius, width)
    """
    original_polygon = Polygon(points)
    border_line = LineString(points)

    min_y = original_polygon.bounds[1]
    max_y = original_polygon.bounds[-1]

    # Extend polygon vertically for hydraulic calculations
    points.insert(0, (original_polygon.bounds[0], max_y + 1))
    points.append((original_polygon.bounds[2], max_y + 1))
    polygon = Polygon(points)

    # Calculate wetted area
    depth_box = hydraulic_depth_box(original_polygon, depth)
    water_line = water_surface_width(original_polygon, depth)
    wet_area = polygon.intersection(depth_box)
    wet_perimeter = border_line.intersection(depth_box)
    wet_water_line = water_line.intersection(polygon)

    # Filter to main channel if multi-channel
    if not allow_multichannel:
        if wet_area.geom_type == "MultiPolygon":
            for poly in wet_area.geoms:
                if poly.bounds[1] == min_y:
                    wet_area = poly
                    break
            wet_perimeter = wet_area.intersection(wet_perimeter)
            wet_water_line = wet_area.intersection(wet_water_line)

    hydraulic_radius = wet_area.area / wet_perimeter.length
    hydraulic_depth = wet_area.area / wet_water_line.length
    width = wet_water_line.length

    return hydraulic_depth, hydraulic_radius, width


def detect_bankfull(points, n_steps=200, min_depth=0.1,
                   allow_multichannel=False, create_plot=False):
    """
    Detect bankfull boundaries in a river cross-section.

    Uses hydraulic depth extrema method to identify bankfull level.

    Args:
        points: List of (distance, elevation) tuples along cross-section
        n_steps: Number of vertical steps for hydraulic depth calculation
        min_depth: Minimum hydraulic depth threshold (meters)
        allow_multichannel: If False, only analyze main channel
        create_plot: If True, return matplotlib figure with diagnostics

    Returns:
        Tuple of (left_distance, right_distance, min_elevation, bankfull_elevation,
                  n_channels, plot_or_dash, smoothing_parameter)
        - left_distance: Distance to left bank boundary
        - right_distance: Distance to right bank boundary
        - min_elevation: Minimum elevation in cross-section
        - bankfull_elevation: Detected bankfull elevation
        - n_channels: Number of channels detected (as string)
        - plot_or_dash: Matplotlib figure if create_plot=True, else "-"
        - smoothing_parameter: Spline smoothing parameter used
    """
    # Make a copy of points to avoid modifying original
    points = list(points)

    original_polygon = Polygon(points)
    border_line = LineString(points)

    min_y = original_polygon.bounds[1]
    max_y = original_polygon.bounds[-1]

    # Extend polygon vertically for hydraulic calculations
    points.insert(0, (original_polygon.bounds[0], max_y + 1))
    points.append((original_polygon.bounds[2], max_y + 1))
    polygon = Polygon(points)

    # Sample depths to test
    depths = np.linspace(min_y + 0.1, max_y - 0.1, n_steps)

    # Calculate hydraulic properties at each depth
    hydraulic_radii = np.array([])
    hydraulic_depths = np.array([])

    for depth in depths:
        depth_box = hydraulic_depth_box(original_polygon, depth)
        water_line = water_surface_width(original_polygon, depth)
        wet_area = polygon.intersection(depth_box)
        wet_perimeter = border_line.intersection(depth_box)
        wet_water_line = water_line.intersection(polygon)

        # Filter to main channel if multi-channel
        if not allow_multichannel:
            if wet_area.geom_type == "MultiPolygon":
                try:
                    for poly in list(wet_area.geoms):
                        if poly.bounds[1] == min_y:
                            wet_area = poly
                            break
                except Exception:
                    pass
                wet_perimeter = wet_area.intersection(wet_perimeter)
                wet_water_line = wet_area.intersection(wet_water_line)

        hydraulic_radii = np.append(hydraulic_radii,
                                    wet_area.area / wet_perimeter.length)
        hydraulic_depths = np.append(hydraulic_depths,
                                     wet_area.area / wet_water_line.length)

    # Fit spline and find maxima
    depth_maxima, hydraulic_depth_maxima, smoothing_param, fitted_values = \
        fit_spline(depths, hydraulic_depths)

    # Select bankfull depth from maxima
    if len(depth_maxima) > 0:
        # Filter maxima by minimum depth threshold
        valid_maxima_indices = []
        for i in range(len(hydraulic_depth_maxima)):
            try:
                if hydraulic_depth_maxima[i] >= min_depth:
                    valid_maxima_indices.append(i)
            except TypeError:
                pass

        # Use first valid maximum, or last depth if none valid
        if len(valid_maxima_indices) > 0:
            bankfull_index = valid_maxima_indices[0]
            bankfull_line = water_surface_width(original_polygon,
                                               depth_maxima[bankfull_index])
            depth_box = hydraulic_depth_box(original_polygon,
                                           depth_maxima[bankfull_index])
        else:
            bankfull_line = water_surface_width(original_polygon, depths[-1])
            depth_box = hydraulic_depth_box(original_polygon, depths[-1])
    else:
        bankfull_line = water_surface_width(original_polygon, depths[-1])
        depth_box = hydraulic_depth_box(original_polygon, depths[-1])

    # Calculate bankfull wetted area
    wet_area = polygon.intersection(depth_box)
    boundary_ok = ()
    area = 0

    if wet_area.geom_type == "MultiPolygon":
        n_channels = str(len(list(wet_area.geoms)))
        # Find main channel (contains minimum elevation)
        for wet_polygon in list(wet_area.geoms):
            if wet_polygon.bounds[1] == min_y:
                area = wet_polygon.area
                boundary_ok = wet_polygon.bounds
    else:
        boundary_ok = wet_area.bounds
        n_channels = "1"

    # Create diagnostic plot if requested
    if create_plot:
        import matplotlib.pyplot as plt

        plt.rcParams["figure.figsize"] = (10, 10)
        fig, ax = plt.subplots(ncols=2, sharey=True)

        # Plot cross-section with bankfull line
        ax[0].plot(*polygon.exterior.xy, 'k', label='cross section')
        ax[0].hlines(depth_maxima[bankfull_index],
                    original_polygon.bounds[0],
                    original_polygon.bounds[2],
                    colors='red', linestyles='--')
        ax[0].legend()

        # Plot hydraulic depth profile
        ax[1].plot(hydraulic_depths, depths, label='actual')
        ax[1].plot(fitted_values, depths, label='smoothed')
        ax[1].hlines(depth_maxima[bankfull_index],
                    min(hydraulic_depths), max(hydraulic_depths),
                    colors='red', linestyles='--', label='bankfull')

        ax[0].set_ylabel('elevation (m)')
        ax[0].set_xlabel('distance along cross-section (m)')
        ax[1].set_xlabel('hydraulic depth (m)')
        ax[1].legend()

        return (boundary_ok[0], boundary_ok[2], wet_area.bounds[1],
                wet_area.bounds[3], n_channels, fig, smoothing_param)
    else:
        return (boundary_ok[0], boundary_ok[2], wet_area.bounds[1],
                wet_area.bounds[3], n_channels, "-", smoothing_param)
