echo "=================================================================="
echo "CAN BUS SECURITY - ENVIRONMENT VERIFICATION"
echo "=================================================================="
echo ""

# Check Ubuntu version
echo "1. Checking Ubuntu version..."
if [ -f /etc/lsb-release ]; then
    source /etc/lsb-release
    echo "   OS: $DISTRIB_ID $DISTRIB_RELEASE"
    echo "   ✓ Ubuntu detected"
else
    echo "   ✗ Not Ubuntu or /etc/lsb-release missing"
fi

echo ""

# Check kernel version
echo "2. Checking kernel version..."
kernel_version=$(uname -r)
echo "   Kernel: $kernel_version"
echo "   ✓ Kernel version checked"

echo ""

# Check if vcan module is available
echo "3. Checking vcan kernel module..."
if lsmod | grep -q vcan; then
    echo "   ✓ vcan module loaded"
else
    echo "   ⚠ vcan module not loaded, attempting to load..."
    sudo modprobe vcan
    if lsmod | grep -q vcan; then
        echo "   ✓ vcan module loaded successfully"
    else
        echo "   ✗ Failed to load vcan module"
    fi
fi

echo ""

# Check CAN utilities
echo "4. Checking CAN utilities..."
if command -v candump &> /dev/null; then
    echo "   ✓ candump found: $(which candump)"
else
    echo "   ✗ candump not found"
fi

if command -v cansend &> /dev/null; then
    echo "   ✓ cansend found: $(which cansend)"
else
    echo "   ✗ cansend not found"
fi

echo ""

# Check Python
echo "5. Checking Python installation..."
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version)
    echo "   ✓ Python found: $python_version"
else
    echo "   ✗ Python3 not found"
fi

echo ""

# Check virtual environment
echo "6. Checking virtual environment..."
if [ -d "venv" ]; then
    echo "   ✓ Virtual environment exists"
    
    # Try to activate and check
    source venv/bin/activate
    if [ -n "$VIRTUAL_ENV" ]; then
        echo "   ✓ Virtual environment activated"
        echo "   Path: $VIRTUAL_ENV"
    else
        echo "   ✗ Failed to activate virtual environment"
    fi
else
    echo "   ✗ Virtual environment not found"
fi

echo ""

# Check Python packages
echo "7. Checking Python packages..."
packages=("python-can" "numpy" "pandas" "matplotlib" "seaborn" "scipy")

for pkg in "${packages[@]}"; do
    if pip show "$pkg" &> /dev/null; then
        version=$(pip show "$pkg" | grep Version | awk '{print $2}')
        echo "   ✓ $pkg ($version)"
    else
        echo "   ✗ $pkg not installed"
    fi
done

echo ""

# Check required Python files
echo "8. Checking required Python files..."
python_files=(
    "baseline_traffic.py"
    "latency_measurement.py"
    "attack_high_priority.py"
    "attack_random_id.py"
    "attack_targeted.py"
    "intrusion_detection.py"
    "traffic_shaping.py"
    "message_authentication.py"
    "data_collector.py"
    "experiment_controller_enhanced.py"
    "run_complete_experiments.py"
    "comprehensive_analysis.py"
)

missing_count=0
for file in "${python_files[@]}"; do
    if [ -f "$file" ]; then
        echo "   ✓ $file"
    else
        echo "   ✗ $file (MISSING)"
        missing_count=$((missing_count + 1))
    fi
done

echo ""

# Check directories
echo "9. Checking directory structure..."
dirs=("logs" "results" "plots" "data" "docs")

for dir in "${dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "   ✓ $dir/"
    else
        echo "   ⚠ $dir/ (creating...)"
        mkdir -p "$dir"
    fi
done

echo ""

# Check disk space
echo "10. Checking disk space..."
available_space=$(df -h . | awk 'NR==2 {print $4}')
echo "    Available space: $available_space"
echo "    ✓ Disk space checked"

echo ""

# Check memory
echo "11. Checking available memory..."
total_mem=$(free -h | awk 'NR==2 {print $2}')
available_mem=$(free -h | awk 'NR==2 {print $7}')
echo "    Total memory: $total_mem"
echo "    Available memory: $available_mem"
echo "    ✓ Memory checked"

echo ""

# Test CAN interface creation
echo "12. Testing CAN interface creation..."
if sudo ip link add dev vcan_test type vcan 2>/dev/null; then
    if sudo ip link set up vcan_test 2>/dev/null; then
        echo "    ✓ Successfully created and activated vcan_test"
        sudo ip link delete vcan_test 2>/dev/null
        echo "    ✓ Cleaned up test interface"
    else
        echo "    ✗ Failed to activate test interface"
        sudo ip link delete vcan_test 2>/dev/null
    fi
else
    echo "    ✗ Failed to create test interface"
fi

echo ""

# Summary
echo "=================================================================="
echo "VERIFICATION SUMMARY"
echo "=================================================================="

if [ $missing_count -eq 0 ]; then
    echo "✓ All Python files present"
else
    echo "✗ $missing_count Python file(s) missing"
fi

echo ""
echo "Status: "
if [ $missing_count -eq 0 ]; then
    echo "  ✓ Environment ready for experiments"
    echo ""
    echo "Next steps:"
    echo "  1. Run quick test: ./03_quick_test.sh"
    echo "  2. Run full experiments: ./01_run_all_experiments.sh"
else
    echo "  ⚠ Some files missing - create them before running experiments"
fi

echo "=================================================================="