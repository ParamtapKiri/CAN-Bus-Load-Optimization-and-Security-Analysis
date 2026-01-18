# File: ~/can_project/baseline_traffic.py

import can
import time
import threading
import logging
from dataclasses import dataclass
from typing import List
import random

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class CANMessage:
    """Definition of a periodic CAN message"""
    can_id: int
    period_ms: float
    data_length: int
    name: str
    ecu: str

class PeriodicMessageSender:
    """Sends a specific message periodically"""
    
    def __init__(self, bus: can.Bus, message: CANMessage, jitter_percent: float = 0.0):
        self.bus = bus
        self.message = message
        self.jitter_percent = jitter_percent
        self.running = False
        self.thread = None
        self.sent_count = 0
        
    def _generate_data(self) -> List[int]:
        """Generate realistic data payload"""
        # For baseline, use incrementing counter + random data
        data = [0] * self.message.data_length
        data[0] = self.sent_count & 0xFF
        data[1] = (self.sent_count >> 8) & 0xFF
        
        # Fill rest with pseudo-random but deterministic data
        for i in range(2, self.message.data_length):
            data[i] = (self.sent_count * (i + 1)) & 0xFF
        
        return data
    
    def _send_loop(self):
        """Main sending loop with jitter simulation"""
        period_sec = self.message.period_ms / 1000.0
        
        while self.running:
            # Add jitter if configured
            if self.jitter_percent > 0:
                jitter_range = period_sec * self.jitter_percent
                jitter = random.uniform(-jitter_range, jitter_range)
                actual_period = period_sec + jitter
            else:
                actual_period = period_sec
            
            # Create and send message
            msg = can.Message(
                arbitration_id=self.message.can_id,
                data=self._generate_data(),
                is_extended_id=False,
                timestamp=time.time()
            )
            
            try:
                self.bus.send(msg)
                self.sent_count += 1
            except can.CanError as e:
                logger.error(f"Error sending {self.message.name}: {e}")
            
            time.sleep(actual_period)
    
    def start(self):
        """Start periodic transmission"""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._send_loop, daemon=True)
            self.thread.start()
            logger.info(f"Started sender for {self.message.name} (ID: 0x{self.message.can_id:03X})")
    
    def stop(self):
        """Stop periodic transmission"""
        if self.running:
            self.running = False
            if self.thread:
                self.thread.join(timeout=2.0)
            logger.info(f"Stopped sender for {self.message.name} (sent {self.sent_count} messages)")

class BaselineCANSystem:
    """Complete baseline CAN system with multiple ECUs"""
    
    # Define baseline message set
    MESSAGES = [
        CANMessage(0x0C0, 10, 8, "Engine_RPM", "Engine_ECU"),
        CANMessage(0x0D0, 20, 8, "Vehicle_Speed", "Speedometer_ECU"),
        CANMessage(0x0E0, 20, 8, "Throttle_Position", "Engine_ECU"),
        CANMessage(0x100, 10, 8, "Brake_Pressure", "Brake_ECU"),
        CANMessage(0x110, 10, 8, "Steering_Angle", "Steering_ECU"),
        CANMessage(0x120, 20, 8, "ABS_Status", "Brake_ECU"),
        CANMessage(0x130, 100, 8, "Airbag_Status", "Safety_ECU"),
        CANMessage(0x500, 1000, 4, "Door_Status", "Body_ECU"),
        CANMessage(0x510, 100, 8, "Climate_Control", "HVAC_ECU"),
        CANMessage(0x700, 100, 8, "Infotainment", "Media_ECU"),
    ]
    
    def __init__(self, interface: str = 'vcan0', bitrate: int = 500000):
        self.interface = interface
        self.bitrate = bitrate  # bits per second
        self.bus = None
        self.senders: List[PeriodicMessageSender] = []
        
    def initialize(self):
        """Initialize CAN bus connection"""
        try:
            self.bus = can.interface.Bus(
                channel=self.interface,
                bustype='socketcan'
            )
            logger.info(f"Initialized CAN bus on {self.interface}")
            
            # Create senders for all messages
            for msg in self.MESSAGES:
                sender = PeriodicMessageSender(self.bus, msg, jitter_percent=0.05)
                self.senders.append(sender)
                
        except Exception as e:
            logger.error(f"Failed to initialize CAN bus: {e}")
            raise
    
    def start(self):
        """Start all periodic message senders"""
        logger.info("Starting baseline CAN system...")
        for sender in self.senders:
            sender.start()
        logger.info(f"All {len(self.senders)} senders started")
    
    def stop(self):
        """Stop all senders and shutdown bus"""
        logger.info("Stopping baseline CAN system...")
        for sender in self.senders:
            sender.stop()
        
        if self.bus:
            self.bus.shutdown()
        
        logger.info("Baseline system stopped")
    
    def calculate_theoretical_load(self) -> float:
        """Calculate theoretical bus utilization"""
        # CAN frame sizes (with bit stuffing overhead)
        bit_stuffing_overhead = 1.2  # 20% worst case
        
        total_bits_per_second = 0
        
        for msg in self.MESSAGES:
            # Frame structure: 47 bits overhead + 8*DLC data bits
            frame_bits = (47 + 8 * msg.data_length) * bit_stuffing_overhead
            
            # Messages per second
            msg_per_sec = 1000 / msg.period_ms
            
            # Total bits for this message
            bits_this_msg = frame_bits * msg_per_sec
            
            total_bits_per_second += bits_this_msg
            
            logger.debug(f"{msg.name}: {frame_bits:.1f} bits/frame, "
                        f"{msg_per_sec:.2f} msg/s, {bits_this_msg:.1f} bits/s")
        
        bus_utilization = (total_bits_per_second / self.bitrate) * 100
        
        logger.info(f"Theoretical bus load: {bus_utilization:.2f}%")
        logger.info(f"Total bits/sec: {total_bits_per_second:.1f}")
        logger.info(f"Bus capacity: {self.bitrate} bits/sec")
        
        return bus_utilization

# Main execution
if __name__ == "__main__":
    # Create baseline system
    system = BaselineCANSystem(interface='vcan0', bitrate=500000)
    
    # Initialize
    system.initialize()
    
    # Calculate expected load
    load = system.calculate_theoretical_load()
    
    # Start traffic generation
    system.start()
    
    try:
        # Run for 60 seconds
        logger.info("Baseline system running. Press Ctrl+C to stop...")
        time.sleep(60)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        system.stop()