#!/bin/bash
# File: ~/can_project/00_master_setup.sh

echo "=================================================================="
echo "CAN BUS SECURITY RESEARCH - COMPLETE ENVIRONMENT SETUP"
echo "=================================================================="
echo ""
echo "This script will set up the complete research environment"
echo "Estimated time: 5-10 minutes"
echo ""
read -p "Press Enter to continue..."

# Check if running on Ubuntu
if [ ! -f /etc/lsb-release ]; then
    echo "Error: This script requires Ubuntu Linux"
    exit 1
fi

# Check Ubuntu version
source /etc/lsb-release
if [[ "$DISTRIB_RELEASE" != "22.04" ]]; then
    echo "Warning: This script is designed for Ubuntu 22.04"
    echo "Current version: $DISTRIB_RELEASE"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Create project directory
echo "Step 1: Creating project directory..."
mkdir -p ~/can_project
cd ~/can_project

# Create subdirectories
mkdir -p logs
mkdir -p results
mkdir -p plots
mkdir -p data
mkdir -p docs

echo "✓ Project structure created"

# Update system
echo ""
echo "Step 2: Updating system packages..."
sudo apt update
sudo apt upgrade -y

echo "✓ System updated"

# Install system dependencies
echo ""
echo "Step 3: Installing system dependencies..."
sudo apt install -y \
    build-essential \
    linux-headers-$(uname -r) \
    can-utils \
    iproute2 \
    net-tools \
    ifstat \
    htop \
    sysstat \
    ntp \
    git \
    curl \
    wget \
    python3 \
    python3-pip \
    python3-venv \
    python3-dev

echo "✓ System dependencies installed"

# Load CAN kernel module
echo ""
echo "Step 4: Setting up CAN kernel module..."
sudo modprobe vcan

# Make it persistent
if ! grep -q "vcan" /etc/modules; then
    echo "vcan" | sudo tee -a /etc/modules
    echo "✓ vcan module added to /etc/modules (will load on boot)"
else
    echo "✓ vcan module already in /etc/modules"
fi

echo "✓ CAN kernel module configured"

# Create Python virtual environment
echo ""
echo "Step 5: Creating Python virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo "✓ Virtual environment created"

# Upgrade pip
echo ""
echo "Step 6: Upgrading pip..."
pip install --upgrade pip setuptools wheel

echo "✓ pip upgraded"

# Install Python packages
echo ""
echo "Step 7: Installing Python packages..."
pip install python-can
pip install numpy
pip install pandas
pip install matplotlib
pip install seaborn
pip install scipy
pip install statsmodels
pip install jupyter
pip install ipython

echo "✓ Python packages installed"

# Create virtual CAN interface setup script
echo ""
echo "Step 8: Creating CAN interface setup script..."
cat > setup_vcan.sh << 'EOF'
#!/bin/bash
# Setup virtual CAN interfaces

# Load kernel module
sudo modprobe vcan

# Remove existing interfaces
sudo ip link delete vcan0 2>/dev/null

# Create and activate vcan0
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0

echo "Virtual CAN interface vcan0 is ready"
ip link show vcan0
EOF

chmod +x setup_vcan.sh

echo "✓ CAN interface setup script created"

# Test CAN setup
echo ""
echo "Step 9: Testing CAN setup..."
./setup_vcan.sh

if ip link show vcan0 &> /dev/null; then
    echo "✓ CAN interface test successful"
else
    echo "✗ CAN interface test failed"
    exit 1
fi

# Create requirements.txt
echo ""
echo "Step 10: Creating requirements.txt..."
cat > requirements.txt << 'EOF'
python-can>=4.0.0
numpy>=1.21.0
pandas>=1.3.0
matplotlib>=3.4.0
seaborn>=0.11.0
scipy>=1.7.0
statsmodels>=0.13.0
jupyter>=1.0.0
ipython>=7.26.0
EOF

echo "✓ requirements.txt created"

# Create project README
echo ""
echo "Step 11: Creating project README..."
cat > README.md << 'EOF'
# CAN Bus Security Research Project

## PhD-Level Implementation

This project provides a complete software-only implementation for analyzing CAN bus security under message flooding attacks.

## Quick Start

1. Setup environment:
```bash
   ./00_master_setup.sh
```

2. Activate virtual environment:
```bash
   source venv/bin/activate
```

3. Setup CAN interface:
```bash
   ./setup_vcan.sh
```

4. Run complete experiments:
```bash
   ./01_run_all_experiments.sh
```

5. Analyze results:
```bash
   ./02_analyze_all_results.sh
```

## Project Structure
```
can_project/
├── 00_master_setup.sh              # Initial setup
├── 01_run_all_experiments.sh       # Run all experiments
├── 02_analyze_all_results.sh       # Analyze all results
├── baseline_traffic.py             # Baseline traffic generator
├── latency_measurement.py          # Latency measurement
├── attack_high_priority.py         # High-priority attack
├── attack_random_id.py             # Random ID attack
├── attack_targeted.py              # Targeted attack
├── intrusion_detection.py          # IDS implementation
├── traffic_shaping.py              # Traffic shaping
├── message_authentication.py       # Authentication
├── data_collector.py               # Data collection
├── experiment_controller_enhanced.py  # Experiment controller
├── run_complete_experiments.py     # Experiment runner
├── comprehensive_analysis.py       # Analysis script
├── logs/                           # Experiment results
├── results/                        # Processed results
├── plots/                          # Generated plots
└── docs/                           # Documentation
```

## Documentation

See individual Python files for detailed documentation.

## Requirements

- Ubuntu 22.04 LTS
- Python 3.10+
- 4GB RAM
- 10GB disk space

## License

Academic use only.
EOF

echo "✓ README.md created"

# Verify Python installation
echo ""
echo "Step 12: Verifying Python installation..."
python --version
pip list | grep -E "python-can|numpy|pandas|matplotlib"

echo "✓ Python installation verified"

# Create completion marker
touch .setup_complete

# Print summary
echo ""
echo "=================================================================="
echo "SETUP COMPLETE!"
echo "=================================================================="
echo ""
echo "Project directory: ~/can_project"
echo "Virtual environment: ~/can_project/venv"
echo ""
echo "Next steps:"
echo "  1. Activate virtual environment:"
echo "     cd ~/can_project"
echo "     source venv/bin/activate"
echo ""
echo "  2. Create Python source files (all the .py files from previous parts)"
echo ""
echo "  3. Run experiments:"
echo "     ./01_run_all_experiments.sh"
echo ""
echo "=================================================================="