import can
import time
import csv
import threading
import logging
from collections import defaultdict
from typing import Dict, List
import queue

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CANDataCollector:
    """Comprehensive CAN bus data collector for analysis"""
    
    def __init__(self, interface: str = 'vcan0'):
        self.interface = interface
        self.bus = None
        
        # Data storage
        self.messages: List[Dict] = []
        self.message_lock = threading.Lock()
        
        # Statistics
        self.message_counts: Dict[int, int] = defaultdict(int)
        self.first_timestamp: float = 0
        self.last_timestamp: float = 0
        
        # Collection control
        self.running = False
        self.collector_thread = None
    
    def initialize(self):
        """Initialize CAN bus connection"""
        self.bus = can.interface.Bus(channel=self.interface, bustype='socketcan')
        logger.info(f"Data collector initialized on {self.interface}")
    
    def _collection_loop(self):
        """Main data collection loop"""
        logger.info("Starting data collection...")
        
        while self.running:
            msg = self.bus.recv(timeout=0.1)
            
            if msg is None:
                continue
            
            timestamp = time.time()
            
            # Record message
            with self.message_lock:
                message_record = {
                    'timestamp': timestamp,
                    'can_id': msg.arbitration_id,
                    'dlc': len(msg.data),
                    'data': list(msg.data),
                    'is_extended': msg.is_extended_id,
                    'is_error': msg.is_error_frame,
                    'is_remote': msg.is_remote_frame
                }
                
                self.messages.append(message_record)
                self.message_counts[msg.arbitration_id] += 1
                
                if self.first_timestamp == 0:
                    self.first_timestamp = timestamp
                
                self.last_timestamp = timestamp
    
    def start_collection(self):
        """Start collecting data"""
        if not self.running:
            self.running = True
            self.collector_thread = threading.Thread(target=self._collection_loop, daemon=True)
            self.collector_thread.start()
            logger.info("Data collection started")
    
    def stop_collection(self):
        """Stop collecting data"""
        if self.running:
            self.running = False
            if self.collector_thread:
                self.collector_thread.join(timeout=2.0)
            logger.info("Data collection stopped")
    
    def save_to_csv(self, filename: str):
        """Save collected data to CSV"""
        with self.message_lock:
            logger.info(f"Saving {len(self.messages)} messages to {filename}")
            
            with open(filename, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['timestamp', 'can_id', 'dlc', 'data_hex', 
                               'is_extended', 'is_error', 'is_remote'])
                
                for msg in self.messages:
                    data_hex = ''.join(f'{b:02X}' for b in msg['data'])
                    writer.writerow([
                        f"{msg['timestamp']:.6f}",
                        f"0x{msg['can_id']:03X}",
                        msg['dlc'],
                        data_hex,
                        msg['is_extended'],
                        msg['is_error'],
                        msg['is_remote']
                    ])
            
            logger.info(f"Data saved to {filename}")
    
    def get_statistics(self) -> Dict:
        """Get collection statistics"""
        with self.message_lock:
            duration = self.last_timestamp - self.first_timestamp if self.first_timestamp > 0 else 0
            total_messages = len(self.messages)
            
            return {
                'total_messages': total_messages,
                'duration_seconds': duration,
                'message_rate': total_messages / duration if duration > 0 else 0,
                'unique_ids': len(self.message_counts),
                'id_counts': dict(self.message_counts)
            }
    
    def clear_data(self):
        """Clear collected data"""
        with self.message_lock:
            self.messages.clear()
            self.message_counts.clear()
            self.first_timestamp = 0
            self.last_timestamp = 0
            logger.info("Data cleared")
    
    def shutdown(self):
        """Shutdown collector"""
        self.stop_collection()
        if self.bus:
            self.bus.shutdown()