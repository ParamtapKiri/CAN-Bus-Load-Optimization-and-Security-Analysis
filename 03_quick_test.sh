echo "=================================================================="
echo "CAN BUS SECURITY - QUICK FUNCTIONALITY TEST"
echo "=================================================================="
echo ""
echo "This will run a quick 5-minute test of all components"
echo ""
read -p "Press Enter to start..."

# Activate virtual environment
source venv/bin/activate

# Setup CAN interface
./setup_vcan.sh

# Create test output directory
test_dir="logs/quick_test_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$test_dir"

echo ""
echo "Test 1: Baseline Traffic (10 seconds)"
echo "--------------------------------------------------"
timeout 10 python baseline_traffic.py > "$test_dir/test1_baseline.log" 2>&1 &
baseline_pid=$!

# Monitor in another terminal
timeout 10 candump vcan0 > "$test_dir/test1_candump.log" 2>&1 &
candump_pid=$!

wait $baseline_pid
wait $candump_pid

if [ -s "$test_dir/test1_candump.log" ]; then
    echo "✓ Baseline traffic test passed"
    echo "  Messages captured: $(wc -l < $test_dir/test1_candump.log)"
else
    echo "✗ Baseline traffic test failed"
fi

sleep 2

echo ""
echo "Test 2: Attack Simulation (10 seconds)"
echo "--------------------------------------------------"
cat > "$test_dir/test_attack.py" << 'EOF'
import sys
sys.path.append('/home/claude/can_project')
from attack_high_priority import HighPriorityFloodingAttack, AttackConfiguration
import can
import time

bus = can.interface.Bus(channel='vcan0', bustype='socketcan')
config = AttackConfiguration(
    attack_id_min=0x001,
    attack_id_max=0x010,
    message_rate=2000.0,
    data_length=8,
    duration=10.0,
    burst_mode=False
)

attack = HighPriorityFloodingAttack(bus, config)
attack.start()
time.sleep(10)
attack.stop()
stats = attack.get_statistics()
print(f"Attack test: {stats['messages_sent']} messages sent")
bus.shutdown()
EOF

python "$test_dir/test_attack.py" > "$test_dir/test2_attack.log" 2>&1

if [ $? -eq 0 ]; then
    echo "✓ Attack simulation test passed"
else
    echo "✗ Attack simulation test failed"
fi

sleep 2

echo ""
echo "Test 3: Latency Measurement (10 seconds)"
echo "--------------------------------------------------"
cat > "$test_dir/test_latency.py" << 'EOF'
import sys
sys.path.append('/home/claude/can_project')
from latency_measurement import LatencyMeasurementSystem
import time

lms = LatencyMeasurementSystem('vcan0')
lms.initialize()
lms.start_receiver()

for i in range(50):
    lms.send_probe_message(0x100, i)
    time.sleep(0.05)

time.sleep(1)
stats = lms.get_statistics(0x100)
print(f"Latency test: {stats['count']} probes, mean={stats['mean_ms']:.3f}ms")
lms.shutdown()
EOF

python "$test_dir/test_latency.py" > "$test_dir/test3_latency.log" 2>&1

if [ $? -eq 0 ]; then
    echo "✓ Latency measurement test passed"
else
    echo "✗ Latency measurement test failed"
fi

sleep 2

echo ""
echo "Test 4: Data Collection (10 seconds)"
echo "--------------------------------------------------"
cat > "$test_dir/test_collector.py" << 'EOF'
import sys
sys.path.append('/home/claude/can_project')
from data_collector import CANDataCollector
import time

collector = CANDataCollector('vcan0')
collector.initialize()
collector.start_collection()
time.sleep(10)
collector.stop_collection()
stats = collector.get_statistics()
print(f"Collection test: {stats['total_messages']} messages collected")
collector.shutdown()
EOF

# Start baseline traffic
timeout 10 python baseline_traffic.py > /dev/null 2>&1 &

# Run collector test
python "$test_dir/test_collector.py" > "$test_dir/test4_collector.log" 2>&1

if [ $? -eq 0 ]; then
    echo "✓ Data collection test passed"
else
    echo "✗ Data collection test failed"
fi

echo ""
echo "=================================================================="
echo "QUICK TEST COMPLETE"
echo "=================================================================="
echo ""
echo "Test results saved to: $test_dir"
echo ""
echo "If all tests passed, you can proceed with full experiments:"
echo "  ./01_run_all_experiments.sh"
echo ""
echo "=================================================================="