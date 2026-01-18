import can
import time
import threading
import queue
import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List
import csv

@dataclass
class LatencyRecord:
    """Single latency measurement record"""
    send_time: float
    receive_time: float
    can_id: int
    sequence_number: int
    latency_ms: float = field(init=False)
    
    def __post_init__(self):
        self.latency_ms = (self.receive_time - self.send_time) * 1000

class LatencyMeasurementSystem:
    """System for measuring end-to-end latency of CAN messages"""
    
    def __init__(self, interface: str = 'vcan0'):
        self.interface = interface
        self.bus = None
        
        # Tracking structures
        self.pending_messages: Dict[tuple, float] = {}  # (can_id, seq) -> send_time
        self.latency_records: List[LatencyRecord] = []
        
        # Threading
        self.receiver_thread = None
        self.running = False
        
        # Statistics
        self.stats_lock = threading.Lock()
    
    def initialize(self):
        """Initialize CAN bus"""
        self.bus = can.interface.Bus(channel=self.interface, bustype='socketcan')
    
    def send_probe_message(self, can_id: int, sequence: int):
        """Send a timestamped probe message"""
        # Encode sequence number in first 4 bytes
        data = [
            sequence & 0xFF,
            (sequence >> 8) & 0xFF,
            (sequence >> 16) & 0xFF,
            (sequence >> 24) & 0xFF,
            0xAA, 0xBB, 0xCC, 0xDD  # Marker bytes
        ]
        
        send_time = time.time()
        
        msg = can.Message(
            arbitration_id=can_id,
            data=data,
            is_extended_id=False
        )
        
        self.bus.send(msg)
        
        # Record send time
        with self.stats_lock:
            self.pending_messages[(can_id, sequence)] = send_time
        
        return send_time
    
    def _receiver_loop(self):
        """Background thread to receive and match messages"""
        while self.running:
            msg = self.bus.recv(timeout=0.1)
            
            if msg is None:
                continue
            
            receive_time = time.time()
            
            # Check if this is a probe message (marker bytes present)
            if len(msg.data) >= 8:
                if (msg.data[4] == 0xAA and msg.data[5] == 0xBB and 
                    msg.data[6] == 0xCC and msg.data[7] == 0xDD):
                    
                    # Extract sequence number
                    sequence = (msg.data[0] | 
                              (msg.data[1] << 8) | 
                              (msg.data[2] << 16) | 
                              (msg.data[3] << 24))
                    
                    key = (msg.arbitration_id, sequence)
                    
                    with self.stats_lock:
                        if key in self.pending_messages:
                            send_time = self.pending_messages.pop(key)
                            
                            record = LatencyRecord(
                                send_time=send_time,
                                receive_time=receive_time,
                                can_id=msg.arbitration_id,
                                sequence_number=sequence
                            )
                            
                            self.latency_records.append(record)
    
    def start_receiver(self):
        """Start background receiver"""
        self.running = True
        self.receiver_thread = threading.Thread(target=self._receiver_loop, daemon=True)
        self.receiver_thread.start()
    
    def stop_receiver(self):
        """Stop background receiver"""
        self.running = False
        if self.receiver_thread:
            self.receiver_thread.join(timeout=2.0)
    
    def get_statistics(self, can_id: int = None) -> Dict:
        """Calculate latency statistics"""
        with self.stats_lock:
            records = self.latency_records
            
            if can_id is not None:
                records = [r for r in records if r.can_id == can_id]
            
            if not records:
                return {}
            
            latencies = [r.latency_ms for r in records]
            
            stats = {
                'count': len(latencies),
                'mean_ms': np.mean(latencies),
                'std_ms': np.std(latencies),
                'min_ms': np.min(latencies),
                'max_ms': np.max(latencies),
                'median_ms': np.median(latencies),
                'p95_ms': np.percentile(latencies, 95),
                'p99_ms': np.percentile(latencies, 99)
            }
            
            return stats
    
    def save_records(self, filename: str):
        """Save latency records to CSV"""
        with self.stats_lock:
            with open(filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['can_id', 'sequence', 'send_time', 'receive_time', 'latency_ms'])
                
                for record in self.latency_records:
                    writer.writerow([
                        f'0x{record.can_id:03X}',
                        record.sequence_number,
                        f'{record.send_time:.6f}',
                        f'{record.receive_time:.6f}',
                        f'{record.latency_ms:.6f}'
                    ])
    
    def shutdown(self):
        """Clean shutdown"""
        self.stop_receiver()
        if self.bus:
            self.bus.shutdown()

# Example usage
if __name__ == "__main__":
    import logging
    
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Initialize measurement system
    lms = LatencyMeasurementSystem('vcan0')
    lms.initialize()
    lms.start_receiver()
    
    # Send probe messages at different priorities
    test_ids = [0x100, 0x200, 0x400, 0x600]
    probes_per_id = 100
    
    logger.info("Sending probe messages...")
    
    for test_id in test_ids:
        for seq in range(probes_per_id):
            lms.send_probe_message(test_id, seq)
            time.sleep(0.01)  # 10 ms interval
    
    # Wait for all responses
    time.sleep(2)
    
    # Calculate and display statistics
    logger.info("\n" + "=" * 80)
    logger.info("LATENCY MEASUREMENT RESULTS")
    logger.info("=" * 80)
    
    for test_id in test_ids:
        stats = lms.get_statistics(test_id)
        if stats:
            logger.info(f"\nCAN ID 0x{test_id:03X}:")
            logger.info(f"  Count: {stats['count']}")
            logger.info(f"  Mean: {stats['mean_ms']:.3f} ms")
            logger.info(f"  Std Dev: {stats['std_ms']:.3f} ms")
            logger.info(f"  Min: {stats['min_ms']:.3f} ms")
            logger.info(f"  Max: {stats['max_ms']:.3f} ms")
            logger.info(f"  95th percentile: {stats['p95_ms']:.3f} ms")
            logger.info(f"  99th percentile: {stats['p99_ms']:.3f} ms")
    
    # Save results
    lms.save_records('logs/latency_baseline.csv')
    logger.info(f"\nLatency records saved to logs/latency_baseline.csv")
    
    # Cleanup
    lms.shutdown()