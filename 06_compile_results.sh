echo "=================================================================="
echo "CAN BUS SECURITY - RESULTS COMPILATION"
echo "=================================================================="
echo ""
echo "This script compiles all results into a single directory"
echo "for easy sharing and publication"
echo ""

# Activate virtual environment
source venv/bin/activate

# Create compilation directory
timestamp=$(date +%Y%m%d_%H%M%S)
comp_dir="results/compiled_results_${timestamp}"
mkdir -p "$comp_dir"

echo "Creating compilation directory: $comp_dir"
echo ""

# Find all experiment directories
exp_dirs=$(find logs -type d -name "exp*_20*" | sort)

if [ -z "$exp_dirs" ]; then
    echo "Error: No experiment directories found"
    exit 1
fi

# Create subdirectories
mkdir -p "$comp_dir/data"
mkdir -p "$comp_dir/plots"
mkdir -p "$comp_dir/reports"
mkdir -p "$comp_dir/latex"
mkdir -p "$comp_dir/raw_logs"

echo "Compiling results..."
echo ""

# Copy and organize files
exp_count=0
for exp_dir in $exp_dirs; do
    exp_count=$((exp_count + 1))
    exp_name=$(basename "$exp_dir")
    
    echo "Processing $exp_name..."
    
    # Copy CSV files
    find "$exp_dir" -name "*.csv" -exec cp {} "$comp_dir/data/" \;
    
    # Copy plots
    find "$exp_dir" -name "*.png" -exec cp {} "$comp_dir/plots/" \;
    
    # Copy JSON reports
    find "$exp_dir" -name "experiment_report_*.json" -exec cp {} "$comp_dir/reports/" \;
    
    # Copy LaTeX tables
    find "$exp_dir" -name "*.tex" -exec cp {} "$comp_dir/latex/" \;
    
    # Copy text summaries
    find "$exp_dir" -name "*.txt" -exec cp {} "$comp_dir/reports/" \;
    
    # Copy raw logs
    find "$exp_dir" -name "*.log" -exec cp {} "$comp_dir/raw_logs/" \;
done

echo ""
echo "Creating master summary..."

# Create master summary document
cat > "$comp_dir/MASTER_SUMMARY.txt" << EOF
================================================================
CAN BUS SECURITY RESEARCH - MASTER SUMMARY
================================================================

Compilation Date: $(date)
Number of Experiments: $exp_count

Experiment Directories Included:
EOF

for exp_dir in $exp_dirs; do
    echo "  - $(basename $exp_dir)" >> "$comp_dir/MASTER_SUMMARY.txt"
done

cat >> "$comp_dir/MASTER_SUMMARY.txt" << EOF

Directory Structure:
  data/          - All CSV data files
  plots/         - All generated plots (PNG)
  reports/       - JSON and text reports
  latex/         - LaTeX tables for papers
  raw_logs/      - Raw experiment logs

File Counts:
  CSV files: $(find "$comp_dir/data" -name "*.csv" | wc -l)
  Plots: $(find "$comp_dir/plots" -name "*.png" | wc -l)
  Reports: $(find "$comp_dir/reports" -name "*.json" | wc -l)
  LaTeX tables: $(find "$comp_dir/latex" -name "*.tex" | wc -l)

================================================================
EOF

# Create README for the compilation
cat > "$comp_dir/README.md" << 'EOF'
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
EOF

# Create archive
echo ""
echo "Creating archive..."
cd results
tar -czf "compiled_results_${timestamp}.tar.gz" "compiled_results_${timestamp}"
cd ..

echo "✓ Archive created: results/compiled_results_${timestamp}.tar.gz"

# Print summary
echo ""
echo "=================================================================="
echo "COMPILATION COMPLETE"
echo "=================================================================="
echo ""
echo "Compilation directory: $comp_dir"
echo ""
echo "Contents:"
echo "  Data files (CSV): $(find "$comp_dir/data" -name "*.csv" | wc -l)"
echo "  Plots (PNG): $(find "$comp_dir/plots" -name "*.png" | wc -l)"
echo "  Reports (JSON): $(find "$comp_dir/reports" -name "*.json" | wc -l)"
echo "  LaTeX tables: $(find "$comp_dir/latex" -name "*.tex" | wc -l)"
echo "  Raw logs: $(find "$comp_dir/raw_logs" -name "*.log" | wc -l)"
echo ""
echo "Archive: results/compiled_results_${timestamp}.tar.gz"
echo "Size: $(du -h results/compiled_results_${timestamp}.tar.gz | awk '{print $1}')"
echo ""
echo "See $comp_dir/README.md for details"
echo "=================================================================="