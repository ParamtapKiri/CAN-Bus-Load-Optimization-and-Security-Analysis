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
