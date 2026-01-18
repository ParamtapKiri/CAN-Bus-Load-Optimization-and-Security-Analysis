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

##Author 
Paramtap Kiri
