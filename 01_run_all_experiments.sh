#!/bin/bash
# File: ~/can_project/01_run_all_experiments.sh

echo "=================================================================="
echo "CAN BUS SECURITY - COMPLETE EXPERIMENTAL CAMPAIGN"
echo "=================================================================="
echo ""
echo "This will run all 4 experiments:"
echo "  1. High-Priority Flooding (multiple intensities)"
echo "  2. Random ID Flooding (multiple distributions)"
echo "  3. Targeted Priority Attack (multiple multipliers)"
echo "  4. Burst Flooding Attack"
echo ""
echo "Estimated total time: 45-60 minutes"
echo ""
read -p "Press Enter to start..."

# Check if setup is complete
if [ ! -f .setup_complete ]; then
    echo "Error: Setup not complete. Run ./00_master_setup.sh first"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Error: Failed to activate virtual environment"
    exit 1
fi

# Setup CAN interface
echo ""
echo "Setting up CAN interface..."
./setup_vcan.sh

if [ $? -ne 0 ]; then
    echo "Error: Failed to setup CAN interface"
    exit 1
fi

# Check if all required Python files exist
echo ""
echo "Checking for required Python files..."
required_files=(
    "baseline_traffic.py"
    "latency_measurement.py"
    "attack_high_priority.py"
    "attack_random_id.py"
    "attack_targeted.py"
    "data_collector.py"
    "experiment_controller_enhanced.py"
    "run_complete_experiments.py"
)

missing_files=0
for file in "${required_files[@]}"; do
    if [ ! -f "$file" ]; then
        echo "✗ Missing: $file"
        missing_files=$((missing_files + 1))
    else
        echo "✓ Found: $file"
    fi
done

if [ $missing_files -gt 0 ]; then
    echo ""
    echo "Error: $missing_files required file(s) missing"
    echo "Please create all Python files before running experiments"
    exit 1
fi

# Create timestamp for this run
timestamp=$(date +%Y%m%d_%H%M%S)
campaign_log="logs/campaign_${timestamp}.log"

echo ""
echo "=================================================================="
echo "Starting experimental campaign at $(date)"
echo "Log file: $campaign_log"
echo "=================================================================="

# Run experiments
python run_complete_experiments.py 2>&1 | tee "$campaign_log"

exit_code=${PIPESTATUS[0]}

if [ $exit_code -eq 0 ]; then
    echo ""
    echo "=================================================================="
    echo "EXPERIMENTAL CAMPAIGN COMPLETED SUCCESSFULLY"
    echo "=================================================================="
    echo "Log file: $campaign_log"
    echo ""
    echo "Next step: Run analysis"
    echo "  ./02_analyze_all_results.sh"
    echo "=================================================================="
else
    echo ""
    echo "=================================================================="
    echo "EXPERIMENTAL CAMPAIGN FAILED"
    echo "=================================================================="
    echo "Check log file: $campaign_log"
    echo "=================================================================="
    exit 1
fi