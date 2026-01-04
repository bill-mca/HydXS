# HydXS Minimal - Bankfull Detection for River Cross-Sections

A streamlined, pure-Python implementation for automatic detection of bankfull boundaries in river cross-sections. This minimal version is designed as a lean foundation for research and development.

Based on work from DeRosa et al. 2018, this package uses hydraulic depth extrema via smoothing to identify bankfull boundaries.

## Key Features

- **Pure Python**: No R dependency - uses scipy for spline interpolation
- **Minimal dependencies**: Only 4 packages (numpy, scipy, shapely, matplotlib)
- **Simple interface**: Single script processes CSV files to visualizations
- **Research-ready**: Clean codebase for experimentation and development

## Installation

```bash
# Clone the repository
git clone https://github.com/sailngarbwm/HydXS.git
cd HydXS
git checkout test-runs  # This minimal version

# Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install the package
pip install -e .
```

## Quick Start

Process cross-section CSV files and generate visualizations:

```bash
python process_cross_sections.py
```

This will:
1. Read all `test_data/cross-section-*.csv` files
2. Detect bankfull boundaries using scipy splines
3. Generate visualization PNGs in `visualizations/`

## Input Format

Cross-section CSV files should have two columns:
- **X**: Distance along cross-section (meters)
- **Y**: Elevation (meters)

Example:
```csv
X,Y
0.0,53.52
1.41,53.56
2.82,53.61
...
```

## Python API

For custom analysis, import the core algorithm:

```python
from HydXS import mainFun

# Your cross-section points as (x, y) tuples
points = [(0.0, 53.5), (1.4, 53.6), (2.8, 53.6), ...]

# Detect bankfull
left_dist, right_dist, _, bankfull_elev, n_channels, _, spar = mainFun(
    pointList=points,
    nVsteps=200,        # Vertical steps for hydraulic depth
    minVdep=0.2,        # Minimum depth threshold (m)
    allow_multichannel=False,
    create_plot=False
)

print(f"Bankfull: {left_dist:.2f}m to {right_dist:.2f}m at {bankfull_elev:.2f}m")
print(f"Channels detected: {n_channels}")
```

## Algorithm Parameters

- **nVsteps** (default: 200): Number of vertical steps to test for hydraulic depth
- **minVdep** (default: 0.2): Minimum hydraulic depth in meters
- **allow_multichannel** (default: False): Whether to allow multi-channel detection
- **maxrun** (default: 3): Maximum attempts if boundary detection hits edges

## Project Structure

```
HydXS/
  HydXS/                          # Core package
    BankFullDetection_NEW.py      # Main bankfull algorithm
    spline_python.py              # Scipy spline interpolation
    __init__.py                   # Package interface
  process_cross_sections.py       # Simple script interface
  pyproject.toml                  # Package configuration
  test_data/                      # Example cross-sections
  visualizations/                 # Generated plots
```

## Development

This minimal version is designed for research and experimentation. The codebase has been ruthlessly streamlined to:
- Remove unnecessary abstractions
- Eliminate external dependencies (R, CLI frameworks, etc.)
- Provide a clean foundation for algorithmic improvements
- Enable rapid prototyping and testing

Key files for algorithm development:
- `HydXS/BankFullDetection_NEW.py` - Core detection logic
- `HydXS/spline_python.py` - Spline smoothing with cross-validation

## Dependencies

- **numpy** - Array operations
- **scipy** - Spline interpolation and optimization
- **shapely** - Geometric operations
- **matplotlib** - Visualization

## License

CC License (see LICENSE file)

## Citation

If you use this code, please cite:
DeRosa et al. 2018 [Add full citation]

## Contributing

This is a research branch. For questions or contributions, please open an issue on GitHub.
