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
