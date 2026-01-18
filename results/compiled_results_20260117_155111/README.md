# CAN Bus Security Research - Compiled Results

This directory contains all results from the experimental campaign.

## Directory Structure

- `data/` - CSV files with raw measurements
- `plots/` - All visualization plots (PNG format)
- `reports/` - JSON and text analysis reports
- `latex/` - LaTeX tables ready for publication
- `raw_logs/` - Raw experiment logs

## Quick Access

### Key Plots
- `latency_comparison_grid.png` - Side-by-side latency comparisons
- `attack_intensity_analysis.png` - Attack rate vs degradation
- `attack_type_comparison.png` - Comparison across attack types
- `priority_impact_analysis.png` - Impact by message priority

### Key Data Files
- `latency_degradation_analysis.csv` - Complete degradation statistics
- `*_latency.csv` - Raw latency measurements
- `*_traffic.csv` - Raw traffic captures

### Reports
- `analysis_summary.txt` - Human-readable summary
- `experiment_report_*.json` - Machine-readable results
- `results_table.tex` - LaTeX table for papers

## Using the Results

### In Research Papers
1. Copy plots from `plots/` directory
2. Include LaTeX tables from `latex/` directory
3. Reference statistics from `reports/analysis_summary.txt`

### For Further Analysis
1. Load CSV files from `data/` using pandas
2. Parse JSON reports from `reports/` for programmatic access

## Citation

If you use these results, please cite:
[Your citation information here]
