#!/bin/bash
# File: ~/can_project/10_final_checklist.sh

echo "=================================================================="
echo "CAN BUS SECURITY RESEARCH - FINAL PROJECT CHECKLIST"
echo "=================================================================="
echo ""

checklist_pass=0
checklist_total=0

# Function to check item
check_item() {
    local description="$1"
    local check_command="$2"
    
    checklist_total=$((checklist_total + 1))
    
    printf "%-60s" "[$checklist_total] $description..."
    
    if eval "$check_command" &> /dev/null; then
        echo " ✓"
        checklist_pass=$((checklist_pass + 1))
        return 0
    else
        echo " ✗"
        return 1
    fi
}

echo "ENVIRONMENT CHECKS"
echo "------------------------------------------------------------------"
check_item "Setup completion marker exists" "[ -f .setup_complete ]"
check_item "Virtual environment exists" "[ -d venv ]"
check_item "CAN utilities installed" "command -v candump"
check_item "Python 3 installed" "command -v python3"
check_item "vcan module available" "lsmod | grep -q vcan || modprobe vcan 2>/dev/null"

echo ""
echo "SOURCE CODE CHECKS"
echo "------------------------------------------------------------------"
check_item "baseline_traffic.py exists" "[ -f baseline_traffic.py ]"
check_item "latency_measurement.py exists" "[ -f latency_measurement.py ]"
check_item "attack_high_priority.py exists" "[ -f attack_high_priority.py ]"
check_item "attack_random_id.py exists" "[ -f attack_random_id.py ]"
check_item "attack_targeted.py exists" "[ -f attack_targeted.py ]"
check_item "intrusion_detection.py exists" "[ -f intrusion_detection.py ]"
check_item "traffic_shaping.py exists" "[ -f traffic_shaping.py ]"
check_item "message_authentication.py exists" "[ -f message_authentication.py ]"
check_item "data_collector.py exists" "[ -f data_collector.py ]"
check_item "experiment_controller_enhanced.py exists" "[ -f experiment_controller_enhanced.py ]"
check_item "run_complete_experiments.py exists" "[ -f run_complete_experiments.py ]"
check_item "comprehensive_analysis.py exists" "[ -f comprehensive_analysis.py ]"

echo ""
echo "SCRIPT CHECKS"
echo "------------------------------------------------------------------"
check_item "00_master_setup.sh exists and executable" "[ -x 00_master_setup.sh ]"
check_item "01_run_all_experiments.sh exists and executable" "[ -x 01_run_all_experiments.sh ]"
check_item "02_analyze_all_results.sh exists and executable" "[ -x 02_analyze_all_results.sh ]"
check_item "03_quick_test.sh exists and executable" "[ -x 03_quick_test.sh ]"
check_item "04_verify_environment.sh exists and executable" "[ -x 04_verify_environment.sh ]"
check_item "06_compile_results.sh exists and executable" "[ -x 06_compile_results.sh ]"
check_item "09_complete_workflow.sh exists and executable" "[ -x 09_complete_workflow.sh ]"

echo ""
echo "PYTHON PACKAGE CHECKS"
echo "------------------------------------------------------------------"
source venv/bin/activate 2>/dev/null
check_item "python-can installed" "python -c 'import can' 2>/dev/null"
check_item "numpy installed" "python -c 'import numpy' 2>/dev/null"
check_item "pandas installed" "python -c 'import pandas' 2>/dev/null"
check_item "matplotlib installed" "python -c 'import matplotlib' 2>/dev/null"
check_item "seaborn installed" "python -c 'import seaborn' 2>/dev/null"
check_item "scipy installed" "python -c 'import scipy' 2>/dev/null"

echo ""
echo "DIRECTORY STRUCTURE CHECKS"
echo "------------------------------------------------------------------"
check_item "logs/ directory exists" "[ -d logs ]"
check_item "results/ directory exists" "[ -d results ]"
check_item "plots/ directory exists" "[ -d plots ]"
check_item "data/ directory exists" "[ -d data ]"
check_item "docs/ directory exists" "[ -d docs ]"

echo ""
echo "OPTIONAL: RESULTS CHECKS"
echo "------------------------------------------------------------------"
check_item "Experiment results exist" "ls logs/exp*_20* &>/dev/null"
check_item "Compiled results exist" "ls results/compiled_results_* &>/dev/null"

echo ""
echo "=================================================================="
echo "CHECKLIST SUMMARY"
echo "=================================================================="
echo ""
echo "Passed: $checklist_pass / $checklist_total checks"
echo ""

percentage=$((checklist_pass * 100 / checklist_total))

if [ $percentage -eq 100 ]; then
    echo "Status: ✓ ALL CHECKS PASSED - System ready!"
    echo ""
    echo "You can now:"
    echo "  - Run complete workflow: ./09_complete_workflow.sh"
    echo "  - Run quick test: ./03_quick_test.sh"
    echo "  - Run experiments: ./01_run_all_experiments.sh"
elif [ $percentage -ge 80 ]; then
    echo "Status: ⚠ MOSTLY READY - Some optional items missing"
    echo ""
    echo "Core functionality should work"
    echo "Review failed checks above"
elif [ $percentage -ge 60 ]; then
    echo "Status: ⚠ PARTIAL SETUP - Important items missing"
    echo ""
    echo "Run: ./00_master_setup.sh"
else
    echo "Status: ✗ INCOMPLETE SETUP - Many items missing"
    echo ""
    echo "Please run: ./00_master_setup.sh"
fi

echo "=================================================================="

exit $((checklist_total - checklist_pass))