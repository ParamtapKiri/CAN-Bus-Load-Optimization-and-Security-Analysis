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
