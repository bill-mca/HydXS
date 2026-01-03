Code Description
HydXS (HYDraulic Depth eXtrema via Smoothing) is a scientific Python package for automatically detecting bankfull boundaries in river cross-sections. It's based on peer-reviewed research (Derosa et al., 2018) and is used in fluvial geomorphology studies.
Architecture
The codebase follows a 5-step pipeline:
Data Wrangling - Converts various input formats to structured DataFrames
Preprocessing - Cleans cross-sections and validates data
Bankfull Modeling - Runs detection algorithm 11 times with randomized smoothing
Output Aggregation - Calculates consensus results (mode/binned statistics)
Result Attachment - Marks points as inside/outside river channel
The core algorithm calculates hydraulic depth across a smoothed spline interpolation and identifies the first maximum as the bankfull boundary.
Tech Stack: Python 3.7, pandas, geopandas, R (via rpy2), Typer CLI, Docker
Current Status: Version 0.1a (alpha) - ~1,500 lines of code
Critical Weaknesses (Experienced Engineer's Opinion)
🚨 BLOCKERS - Must Fix Immediately
Production Debuggers (BankFullDetection_NEW.py:131, 250, HydXS_modelling.py:131)
pdb.set_trace() calls left in production code
Will halt execution and wait for interactive input
Impact: Breaks all automated/production runs
Deprecated pandas API (HydXS_attachModelResults.py:58, xs_preprocessor.py:66)
Uses DataFrame.append() - removed in pandas 2.0+
Code will fail with modern pandas versions
Fix: Replace with pd.concat()
Python 3.7 EOL
Python 3.7 reached end-of-life in June 2023
Security vulnerabilities, no modern package support
Recommendation: Minimum Python 3.9+
⚠️ Major Issues
Insufficient Testing (only 1 integration test)
No unit tests for core algorithm
Single test with trivial 7-point dataset
Risk: High probability of undetected regression bugs
Test coverage appears <10%
Complex R Dependency
Core spline fitting requires R + rpy2 bridge
Major deployment complexity (two language runtimes)
Platform-specific compilation issues common with rpy2
Opinion: Should consider pure-Python spline alternatives (scipy.interpolate)
No Input Validation
Missing checks for required columns, data types, value ranges
Users get cryptic errors deep in execution
No graceful error handling
Poor Error Handling
Inconsistent exception handling (some pass silently, some drop to debugger)
No structured logging (uses scattered print() statements)
Difficult to diagnose failures
📉 Code Quality Issues
Debug Print Statements Everywhere
Should use logging module with configurable verbosity
Currently: noisy output with no control
Inconsistent Type Hints
Some functions fully typed, others not
Makes type checking incomplete
Legacy Artifacts
01_wrangle_cross_section-prev.py still in package
Deprecated /help, /tools, /utils directories
Creates confusion about active code
Parameter Documentation
Algorithm parameters (nVsteps=200, minVdep=0.2) not explained
Users don't understand impact of changes
Black-box behavior
Hardcoded Values
exclude=(239, 648) - specific cross-section IDs in defaults
Parameter name mismatch: CLI shows CurCentre, docstring says RivCentre
🏗️ Architecture Weaknesses
No Configuration File Support
All parameters via CLI flags
Difficult to reproduce runs or share project settings
Output Organization
Dumps 11+ CSV files per run to single directory
No hierarchical structure or cleanup
Incomplete Features
CSV/GIS file input marked "# to do" but exposed in interface
Only DataFrame/GeoDataFrame actually work
Overall Assessment
Maturity: Early alpha - not production-ready
Strengths:
Solid academic foundation (peer-reviewed algorithm)
Reasonable modular architecture
Probabilistic approach (multiple runs) for robustness
Docker support for reproducibility
Fundamental Problems:
Code will break with modern dependencies (pandas 2.0+, Python 3.7 EOL)
Production debuggers make it unusable in automated contexts
R dependency creates deployment complexity without clear justification
Minimal testing means high regression risk
Poor error handling makes it difficult to debug in practice
Verdict: This is research code that's been packaged but not productionized. It would work fine for the original author in a controlled environment, but would cause significant pain for other users or production deployment. Needs substantial engineering work before v1.0.
Recommended Priority:
Remove pdb.set_trace() (1 hour fix)
Fix pandas deprecations (2 hours)
Add comprehensive tests (2-3 days)
Implement proper error handling + logging (1 day)
Consider eliminating R dependency (3-5 days)
Update to Python 3.9+ and pin dependency versions (1 day)