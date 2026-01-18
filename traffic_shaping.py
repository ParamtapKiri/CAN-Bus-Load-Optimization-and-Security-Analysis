import can
import time
import threading
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional
import heapq
from collections import deque

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class MessageSpec:
    """Specification for a scheduled message"""
    can_id: int
    period_ms: float
    deadline_ms: float
    wcet_ms: float  # Worst-case execution (transmission) time
    data_generator: callable
    priority: int = 0  # Calculated priority

@dataclass
class ScheduledMessage:
    """Message with scheduling metadata"""
    spec: MessageSpec
    sequence: int
    release_time: float
    deadline: float
    
    def __lt__(self, other):
        """For priority queue ordering"""
        return self.deadline < other.deadline

class TokenBucketFilter:
    """Token bucket for rate limiting"""
    
    def __init__(self, rate: float, burst_size: int):
        """
        Args:
            rate: Tokens per second
            burst_size: Maximum burst size (tokens)
        """
        self.rate = rate
        self.burst_size = burst_size
        self.tokens = burst_size
        self.last_update = time.time()
        self.lock = threading.Lock()
    
    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens
        
        Returns:
            True if tokens available, False otherwise
        """
        with self.lock:
            now = time.time()
            elapsed = now - self.last_update
            
            # Add new tokens based on elapsed time
            self.tokens = min(
                self.burst_size,
                self.tokens + elapsed * self.rate
            )
            
            self.last_update = now
            
            # Try to consume
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            else:
                return False
    
    def wait_for_tokens(self, tokens: int = 1, timeout: float = 1.0) -> bool:
        """
        Wait until tokens are available
        
        Returns:
            True if acquired, False if timeout
        """
        start = time.time()
        
        while (time.time() - start) < timeout:
            if self.consume(tokens):
                return True
            time.sleep(0.001)  # 1ms sleep
        
        return False

class CANScheduler:
    """Deadline-based CAN message scheduler with traffic shaping"""
    
    def __init__(self, bus: can.Bus, bitrate: int = 500000):
        self.bus = bus
        self.bitrate = bitrate
        
        # Message specifications
        self.message_specs: Dict[int, MessageSpec] = {}
        
        # Scheduling queue (priority queue by deadline)
        self.ready_queue: List[ScheduledMessage] = []
        self.queue_lock = threading.Lock()
        
        # Traffic shaping
        self.global_rate_limiter: Optional[TokenBucketFilter] = None
        self.per_id_limiters: Dict[int, TokenBucketFilter] = {}
        
        # Scheduler state
        self.running = False
        self.scheduler_thread = None
        self.generator_threads: List[threading.Thread] = []
        
        # Statistics
        self.messages_scheduled = 0
        self.messages_sent = 0
        self.deadline_misses = 0
    
    def add_message(self, spec: MessageSpec):
        """Add message to scheduling system"""
        # Calculate priority based on deadline-monotonic
        spec.priority = int(1000000.0 / spec.deadline_ms)  # Lower deadline = higher priority
        
        self.message_specs[spec.can_id] = spec
        logger.info(f"Added message 0x{spec.can_id:03X}: "
                   f"period={spec.period_ms}ms, deadline={spec.deadline_ms}ms, "
                   f"priority={spec.priority}")
    
    def configure_global_rate_limit(self, max_rate: float, burst_size: int = 100):
        """
        Configure global rate limiting
        
        Args:
            max_rate: Maximum messages per second
            burst_size: Maximum burst size
        """
        self.global_rate_limiter = TokenBucketFilter(max_rate, burst_size)
        logger.info(f"Global rate limit configured: {max_rate} msg/s, burst={burst_size}")
    
    def configure_per_id_rate_limit(self, can_id: int, max_rate: float, burst_size: int = 10):
        """Configure per-ID rate limiting"""
        self.per_id_limiters[can_id] = TokenBucketFilter(max_rate, burst_size)
        logger.info(f"Per-ID rate limit for 0x{can_id:03X}: {max_rate} msg/s")
    
    def _message_generator(self, spec: MessageSpec):
        """Generate periodic message releases"""
        sequence = 0
        next_release = time.time()
        period_sec = spec.period_ms / 1000.0
        
        while self.running:
            current_time = time.time()
            
            if current_time >= next_release:
                # Create scheduled message
                scheduled = ScheduledMessage(
                    spec=spec,
                    sequence=sequence,
                    release_time=current_time,
                    deadline=current_time + (spec.deadline_ms / 1000.0)
                )
                
                # Add to ready queue
                with self.queue_lock:
                    heapq.heappush(self.ready_queue, scheduled)
                    self.messages_scheduled += 1
                
                sequence += 1
                next_release += period_sec
            
            # Sleep until next release (with some margin)
            sleep_time = max(0.001, next_release - time.time() - 0.001)
            time.sleep(sleep_time)
    
    def _scheduler_loop(self):
        """Main scheduler loop - dispatches messages"""
        logger.info("Scheduler loop started")
        
        while self.running:
            current_time = time.time()
            
            with self.queue_lock:
                # Check if any messages ready to send
                if not self.ready_queue:
                    continue
                
                # Peek at highest priority (earliest deadline) message
                next_msg = self.ready_queue[0]
                
                # Check if past deadline
                if current_time > next_msg.deadline:
                    # Deadline miss
                    self.deadline_misses += 1
                    heapq.heappop(self.ready_queue)
                    logger.warning(f"Deadline miss for 0x{next_msg.spec.can_id:03X} "
                                 f"seq {next_msg.sequence}, "
                                 f"late by {(current_time - next_msg.deadline)*1000:.2f}ms")
                    continue
                
                # Check rate limiters
                can_pass_global = True
                can_pass_per_id = True
                
                if self.global_rate_limiter:
                    can_pass_global = self.global_rate_limiter.consume(1)
                
                if next_msg.spec.can_id in self.per_id_limiters:
                    can_pass_per_id = self.per_id_limiters[next_msg.spec.can_id].consume(1)
                
                if not (can_pass_global and can_pass_per_id):
                    # Rate limited, wait
                    time.sleep(0.001)
                    continue
                
                # Pop from queue and send
                msg = heapq.heappop(self.ready_queue)
            
            # Generate data and send (outside lock)
            try:
                data = msg.spec.data_generator(msg.sequence)
                
                can_msg = can.Message(
                    arbitration_id=msg.spec.can_id,
                    data=data,
                    is_extended_id=False
                )
                
                self.bus.send(can_msg)
                self.messages_sent += 1
                
            except Exception as e:
                logger.error(f"Error sending message: {e}")
            
            # Small sleep to prevent busy-waiting
            time.sleep(0.0001)
    
    def start(self):
        """Start scheduler"""
        if not self.running:
            self.running = True
            
            # Start message generators
            for spec in self.message_specs.values():
                thread = threading.Thread(
                    target=self._message_generator,
                    args=(spec,),
                    daemon=True
                )
                thread.start()
                self.generator_threads.append(thread)
            
            # Start scheduler
            self.scheduler_thread = threading.Thread(
                target=self._scheduler_loop,
                daemon=True
            )
            self.scheduler_thread.start()
            
            logger.info(f"Scheduler started with {len(self.message_specs)} message types")
    
    def stop(self):
        """Stop scheduler"""
        if self.running:
            self.running = False
            
            if self.scheduler_thread:
                self.scheduler_thread.join(timeout=2.0)
            
            for thread in self.generator_threads:
                thread.join(timeout=1.0)
            
            logger.info("Scheduler stopped")
    
    def get_statistics(self) -> Dict:
        """Get scheduling statistics"""
        return {
            'messages_scheduled': self.messages_scheduled,
            'messages_sent': self.messages_sent,
            'deadline_misses': self.deadline_misses,
            'deadline_miss_ratio': self.deadline_misses / self.messages_scheduled 
                                  if self.messages_scheduled > 0 else 0,
            'queue_length': len(self.ready_queue)
        }

# Test execution
if __name__ == "__main__":
    # Initialize
    bus = can.interface.Bus(channel='vcan0', bustype='socketcan')
    scheduler = CANScheduler(bus, bitrate=500000)
    
    # Define data generators
    def engine_rpm_data(seq):
        return [seq & 0xFF, (seq >> 8) & 0xFF, 0x10, 0x20, 0x30, 0x40, 0x50, 0x60]
    
    def brake_pressure_data(seq):
        return [seq & 0xFF, (seq >> 8) & 0xFF, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF]
    
    # Add messages with deadline-monotonic priorities
    scheduler.add_message(MessageSpec(
        can_id=0x0C0,
        period_ms=10.0,
        deadline_ms=10.0,
        wcet_ms=0.27,  # ~111 bits at 500kbps
        data_generator=engine_rpm_data
    ))
    
    scheduler.add_message(MessageSpec(
        can_id=0x100,
        period_ms=10.0,
        deadline_ms=8.0,  # Tighter deadline = higher priority
        wcet_ms=0.27,
        data_generator=brake_pressure_data
    ))
    
    # Configure rate limiting to prevent flooding
    scheduler.configure_global_rate_limit(max_rate=3000, burst_size=200)
    
    # Start scheduler
    scheduler.start()
    
    try:
        logger.info("Scheduler running for 30 seconds...")
        time.sleep(30)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        scheduler.stop()
        
        stats = scheduler.get_statistics()
        logger.info("\n" + "=" * 80)
        logger.info("SCHEDULER STATISTICS")
        logger.info("=" * 80)
        for key, value in stats.items():
            logger.info(f"{key}: {value}")
        
        bus.shutdown()