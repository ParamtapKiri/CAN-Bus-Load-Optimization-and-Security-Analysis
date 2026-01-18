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
