import can
import time
import threading
import logging
import numpy as np
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import json
from enum import Enum

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ThreatLevel(Enum):
    """Threat severity levels"""
    NORMAL = 0
    SUSPICIOUS = 1
    WARNING = 2
    CRITICAL = 3

@dataclass
class DetectionThresholds:
    """Configurable detection thresholds"""
    # Rate-based thresholds
    rate_anomaly_suspicious: float = 2.0  # Standard deviations
    rate_anomaly_warning: float = 3.0
    rate_anomaly_critical: float = 5.0
    
    # Load-based thresholds
    bus_load_warning: float = 0.70  # 70% utilization
    bus_load_critical: float = 0.85  # 85% utilization
    
    # Entropy thresholds
    entropy_change_warning: float = 0.30  # 30% change from baseline
    entropy_change_critical: float = 0.50  # 50% change
    
    # Burst detection
    burst_threshold_multiplier: float = 3.0  # 3x normal rate
    burst_min_duration_ms: float = 50.0
    
    # New ID detection
    new_id_warning_count: int = 5  # Number of new IDs before warning

@dataclass
class DetectionEvent:
    """Single intrusion detection event"""
    timestamp: float
    threat_level: ThreatLevel
    detection_type: str
    can_id: Optional[int]
    details: Dict
    message: str

class BaselineProfiler:
    """Builds baseline traffic profile for anomaly detection"""
    
    def __init__(self, learning_duration: float = 60.0, bitrate: int = 500000):
        self.learning_duration = learning_duration
        self.bitrate = bitrate
        
        # Baseline statistics per ID
        self.message_counts: Dict[int, int] = defaultdict(int)
        self.first_seen: Dict[int, float] = {}
        self.last_seen: Dict[int, float] = {}
        
        # Overall statistics
        self.total_messages = 0
        self.start_time = 0
        self.end_time = 0
        
        # Calculated baseline
        self.baseline_rates: Dict[int, float] = {}  # msg/s per ID
        self.baseline_rate_std: Dict[int, float] = {}
        self.baseline_ids: set = set()
        self.baseline_entropy: float = 0.0
        self.baseline_bus_load: float = 0.0
    
    def record_message(self, can_id: int, timestamp: float, dlc: int):
        """Record message during learning phase"""
        self.message_counts[can_id] += 1
        self.total_messages += 1
        
        if can_id not in self.first_seen:
            self.first_seen[can_id] = timestamp
        
        self.last_seen[can_id] = timestamp
    
    def calculate_baseline(self):
        """Calculate baseline statistics after learning period"""
        if self.total_messages == 0:
            logger.warning("No messages recorded during baseline learning")
            return
        
        duration = self.end_time - self.start_time
        
        # Calculate rates per ID
        for can_id, count in self.message_counts.items():
            rate = count / duration
            self.baseline_rates[can_id] = rate
            
            # Simple std dev estimation (would be better with multiple samples)
            # Assume Poisson distribution: std = sqrt(rate)
            self.baseline_rate_std[can_id] = np.sqrt(rate) if rate > 0 else 0.1
        
        # Store baseline IDs
        self.baseline_ids = set(self.message_counts.keys())
        
        # Calculate ID entropy
        total = sum(self.message_counts.values())
        probabilities = [count / total for count in self.message_counts.values()]
        self.baseline_entropy = -sum(p * np.log2(p) if p > 0 else 0 for p in probabilities)
        
        # Calculate bus load
        # Assume average frame size
        avg_bits_per_message = 111 * 1.2  # 8-byte message with stuffing
        total_bits = self.total_messages * avg_bits_per_message
        self.baseline_bus_load = (total_bits / duration) / self.bitrate
        
        logger.info("=" * 80)
        logger.info("BASELINE PROFILE CALCULATED")
        logger.info("=" * 80)
        logger.info(f"Learning duration: {duration:.2f}s")
        logger.info(f"Total messages: {self.total_messages}")
        logger.info(f"Unique IDs: {len(self.baseline_ids)}")
        logger.info(f"Baseline entropy: {self.baseline_entropy:.3f}")
        logger.info(f"Baseline bus load: {self.baseline_bus_load * 100:.2f}%")
        logger.info("\nPer-ID baseline rates:")
        for can_id in sorted(self.baseline_rates.keys()):
            logger.info(f"  0x{can_id:03X}: {self.baseline_rates[can_id]:.2f} msg/s "
                       f"(σ={self.baseline_rate_std[can_id]:.2f})")
    
    def save_baseline(self, filename: str):
        """Save baseline profile to file"""
        baseline_data = {
            'learning_duration': self.learning_duration,
            'total_messages': self.total_messages,
            'baseline_rates': {f'0x{k:03X}': v for k, v in self.baseline_rates.items()},
            'baseline_rate_std': {f'0x{k:03X}': v for k, v in self.baseline_rate_std.items()},
            'baseline_ids': [f'0x{id:03X}' for id in self.baseline_ids],
            'baseline_entropy': self.baseline_entropy,
            'baseline_bus_load': self.baseline_bus_load
        }
        
        with open(filename, 'w') as f:
            json.dump(baseline_data, f, indent=2)
        
        logger.info(f"Baseline profile saved to {filename}")

class IntrusionDetectionSystem:
    """Real-time intrusion detection for CAN bus"""
    
    def __init__(self, 
                 interface: str,
                 baseline_profile: BaselineProfiler,
                 thresholds: Optional[DetectionThresholds] = None):
        self.interface = interface
        self.baseline = baseline_profile
        self.thresholds = thresholds or DetectionThresholds()
        
        # CAN bus
        self.bus = None
        
        # Monitoring state
        self.running = False
        self.monitor_thread = None
        
        # Current observation window (1 second sliding window)
        self.window_duration = 1.0
        self.message_buffer: deque = deque()  # (timestamp, can_id, dlc)
        
        # Detection state
        self.detection_events: List[DetectionEvent] = []
        self.current_threat_level = ThreatLevel.NORMAL
        
        # Statistics
        self.messages_monitored = 0
        self.anomalies_detected = 0
        
        # Thread safety
        self.lock = threading.Lock()
    
    def initialize(self):
        """Initialize IDS"""
        self.bus = can.interface.Bus(channel=self.interface, bustype='socketcan')
        logger.info(f"IDS initialized on {self.interface}")
    
    def _calculate_current_statistics(self) -> Dict:
        """Calculate statistics for current observation window"""
        current_time = time.time()
        window_start = current_time - self.window_duration
        
        # Filter messages in current window
        window_messages = [
            (ts, can_id, dlc) for ts, can_id, dlc in self.message_buffer
            if ts >= window_start
        ]
        
        if not window_messages:
            return {
                'message_rate': 0,
                'id_counts': {},
                'entropy': 0,
                'bus_load': 0,
                'unique_ids': set()
            }
        
        # Count messages per ID
        id_counts = defaultdict(int)
        for _, can_id, _ in window_messages:
            id_counts[can_id] += 1
        
        # Calculate entropy
        total = len(window_messages)
        probabilities = [count / total for count in id_counts.values()]
        entropy = -sum(p * np.log2(p) if p > 0 else 0 for p in probabilities)
        
        # Calculate bus load
        avg_bits_per_message = 111 * 1.2
        total_bits = len(window_messages) * avg_bits_per_message
        bus_load = (total_bits / self.window_duration) / self.baseline.bitrate
        
        return {
            'message_rate': len(window_messages) / self.window_duration,
            'id_counts': dict(id_counts),
            'entropy': entropy,
            'bus_load': bus_load,
            'unique_ids': set(id_counts.keys())
        }
    
    def _detect_rate_anomaly(self, current_stats: Dict) -> List[DetectionEvent]:
        """Detect message rate anomalies"""
        events = []
        current_time = time.time()
        
        for can_id, count in current_stats['id_counts'].items():
            current_rate = count / self.window_duration
            
            # Get baseline for this ID
            baseline_rate = self.baseline.baseline_rates.get(can_id, 0)
            baseline_std = self.baseline.baseline_rate_std.get(can_id, 0.1)
            
            if baseline_std == 0:
                baseline_std = 0.1
            
            # Calculate anomaly score (z-score)
            anomaly_score = abs(current_rate - baseline_rate) / baseline_std
            
            # Determine threat level
            threat_level = ThreatLevel.NORMAL
            if anomaly_score >= self.thresholds.rate_anomaly_critical:
                threat_level = ThreatLevel.CRITICAL
            elif anomaly_score >= self.thresholds.rate_anomaly_warning:
                threat_level = ThreatLevel.WARNING
            elif anomaly_score >= self.thresholds.rate_anomaly_suspicious:
                threat_level = ThreatLevel.SUSPICIOUS
            
            if threat_level != ThreatLevel.NORMAL:
                event = DetectionEvent(
                    timestamp=current_time,
                    threat_level=threat_level,
                    detection_type='rate_anomaly',
                    can_id=can_id,
                    details={
                        'current_rate': current_rate,
                        'baseline_rate': baseline_rate,
                        'anomaly_score': anomaly_score
                    },
                    message=f"Rate anomaly for ID 0x{can_id:03X}: "
                           f"current={current_rate:.1f} msg/s, "
                           f"baseline={baseline_rate:.1f} msg/s, "
                           f"score={anomaly_score:.2f}σ"
                )
                events.append(event)
        
        return events
    
    def _detect_bus_overload(self, current_stats: Dict) -> List[DetectionEvent]:
        """Detect overall bus overload"""
        events = []
        current_time = time.time()
        
        current_load = current_stats['bus_load']
        
        threat_level = ThreatLevel.NORMAL
        if current_load >= self.thresholds.bus_load_critical:
            threat_level = ThreatLevel.CRITICAL
        elif current_load >= self.thresholds.bus_load_warning:
            threat_level = ThreatLevel.WARNING
        
        if threat_level != ThreatLevel.NORMAL:
            event = DetectionEvent(
                timestamp=current_time,
                threat_level=threat_level,
                detection_type='bus_overload',
                can_id=None,
                details={
                    'current_load': current_load,
                    'baseline_load': self.baseline.baseline_bus_load,
                    'load_increase': (current_load - self.baseline.baseline_bus_load) / 
                                   self.baseline.baseline_bus_load * 100
                },
                message=f"Bus overload detected: "
                       f"current={current_load*100:.1f}%, "
                       f"baseline={self.baseline.baseline_bus_load*100:.1f}%"
            )
            events.append(event)
        
        return events
    
    def _detect_entropy_anomaly(self, current_stats: Dict) -> List[DetectionEvent]:
        """Detect entropy-based anomalies (ID distribution changes)"""
        events = []
        current_time = time.time()
        
        current_entropy = current_stats['entropy']
        baseline_entropy = self.baseline.baseline_entropy
        
        if baseline_entropy == 0:
            return events
        
        entropy_change = abs(current_entropy - baseline_entropy) / baseline_entropy
        
        threat_level = ThreatLevel.NORMAL
        if entropy_change >= self.thresholds.entropy_change_critical:
            threat_level = ThreatLevel.CRITICAL
        elif entropy_change >= self.thresholds.entropy_change_warning:
            threat_level = ThreatLevel.WARNING
        
        if threat_level != ThreatLevel.NORMAL:
            event = DetectionEvent(
                timestamp=current_time,
                threat_level=threat_level,
                detection_type='entropy_anomaly',
                can_id=None,
                details={
                    'current_entropy': current_entropy,
                    'baseline_entropy': baseline_entropy,
                    'entropy_change_percent': entropy_change * 100
                },
                message=f"Entropy anomaly: "
                       f"current={current_entropy:.3f}, "
                       f"baseline={baseline_entropy:.3f}, "
                       f"change={entropy_change*100:.1f}%"
            )
            events.append(event)
        
        return events
    
    def _detect_new_ids(self, current_stats: Dict) -> List[DetectionEvent]:
        """Detect appearance of new, unseen CAN IDs"""
        events = []
        current_time = time.time()
        
        current_ids = current_stats['unique_ids']
        new_ids = current_ids - self.baseline.baseline_ids
        
        if len(new_ids) >= self.thresholds.new_id_warning_count:
            event = DetectionEvent(
                timestamp=current_time,
                threat_level=ThreatLevel.WARNING,
                detection_type='new_ids',
                can_id=None,
                details={
                    'new_id_count': len(new_ids),
                    'new_ids': [f'0x{id:03X}' for id in sorted(new_ids)]
                },
                message=f"New IDs detected: {len(new_ids)} unknown IDs appeared"
            )
            events.append(event)
        
        return events
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        logger.info("IDS monitoring started")
        
        last_analysis_time = time.time()
        analysis_interval = 1.0  # Analyze every second
        
        while self.running:
            # Receive message
            msg = self.bus.recv(timeout=0.1)
            
            if msg is None:
                continue
            
            timestamp = time.time()
            
            with self.lock:
                # Add to buffer
                self.message_buffer.append((timestamp, msg.arbitration_id, len(msg.data)))
                self.messages_monitored += 1
                
                # Remove old messages from buffer
                cutoff_time = timestamp - self.window_duration - 1.0  # Keep 1s extra
                while self.message_buffer and self.message_buffer[0][0] < cutoff_time:
                    self.message_buffer.popleft()
            
            # Periodic analysis
            if (timestamp - last_analysis_time) >= analysis_interval:
                with self.lock:
                    current_stats = self._calculate_current_statistics()
                    
                    # Run detection algorithms
                    new_events = []
                    new_events.extend(self._detect_rate_anomaly(current_stats))
                    new_events.extend(self._detect_bus_overload(current_stats))
                    new_events.extend(self._detect_entropy_anomaly(current_stats))
                    new_events.extend(self._detect_new_ids(current_stats))
                    
                    # Store events and update threat level
                    if new_events:
                        self.detection_events.extend(new_events)
                        self.anomalies_detected += len(new_events)
                        
                        # Update current threat level to highest detected
                        max_threat = max(event.threat_level for event in new_events)
                        if max_threat.value > self.current_threat_level.value:
                            self.current_threat_level = max_threat
                        
                        # Log events
                        for event in new_events:
                            log_func = logger.warning if event.threat_level.value >= 2 else logger.info
                            log_func(f"[{event.threat_level.name}] {event.message}")
                    else:
                        # No anomalies, reduce threat level gradually
                        if self.current_threat_level != ThreatLevel.NORMAL:
                            self.current_threat_level = ThreatLevel(
                                max(0, self.current_threat_level.value - 1)
                            )
                
                last_analysis_time = timestamp
    
    def start(self):
        """Start IDS monitoring"""
        if not self.running:
            self.running = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
    
    def stop(self):
        """Stop IDS monitoring"""
        if self.running:
            self.running = False
            if self.monitor_thread:
                self.monitor_thread.join(timeout=2.0)
    
    def get_detection_summary(self) -> Dict:
        """Get summary of detections"""
        with self.lock:
            events_by_type = defaultdict(int)
            events_by_level = defaultdict(int)
            
            for event in self.detection_events:
                events_by_type[event.detection_type] += 1
                events_by_level[event.threat_level.name] += 1
            
            return {
                'total_messages_monitored': self.messages_monitored,
                'total_anomalies': self.anomalies_detected,
                'current_threat_level': self.current_threat_level.name,
                'events_by_type': dict(events_by_type),
                'events_by_level': dict(events_by_level)
            }
    
    def save_detection_log(self, filename: str):
        """Save detection events to file"""
        with self.lock:
            events_data = []
            for event in self.detection_events:
                events_data.append({
                    'timestamp': event.timestamp,
                    'threat_level': event.threat_level.name,
                    'detection_type': event.detection_type,
                    'can_id': f'0x{event.can_id:03X}' if event.can_id is not None else None,
                    'message': event.message,
                    'details': event.details
                })
            
            with open(filename, 'w') as f:
                json.dump(events_data, f, indent=2)
        
        logger.info(f"Detection log saved to {filename}")
    
    def shutdown(self):
        """Shutdown IDS"""
        self.stop()
        if self.bus:
            self.bus.shutdown()

# Standalone IDS test
if __name__ == "__main__":
    interface = 'vcan0'
    
    # Phase 1: Learn baseline
    logger.info("=" * 80)
    logger.info("PHASE 1: BASELINE LEARNING")
    logger.info("=" * 80)
    
    profiler = BaselineProfiler(learning_duration=30.0)
    profiler.start_time = time.time()
    
    # Start baseline traffic (would use baseline_traffic.py)
    # For this test, just collect whatever is on the bus
    bus = can.interface.Bus(channel=interface, bustype='socketcan')
    
    learning_end = time.time() + profiler.learning_duration
    while time.time() < learning_end:
        msg = bus.recv(timeout=0.1)
        if msg:
            profiler.record_message(msg.arbitration_id, time.time(), len(msg.data))
    
    profiler.end_time = time.time()
    bus.shutdown()
    
    profiler.calculate_baseline()
    profiler.save_baseline('logs/baseline_profile.json')
    
    # Phase 2: Monitor with IDS
    logger.info("\n" + "=" * 80)
    logger.info("PHASE 2: INTRUSION DETECTION MONITORING")
    logger.info("=" * 80)
    
    ids = IntrusionDetectionSystem(
        interface=interface,
        baseline_profile=profiler,
        thresholds=DetectionThresholds()
    )
    
    ids.initialize()
    ids.start()
    
    # Monitor for 60 seconds
    try:
        logger.info("IDS monitoring for 60 seconds. Launch attacks to test detection...")
        time.sleep(60)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        ids.stop()
        
        # Print summary
        summary = ids.get_detection_summary()
        
        logger.info("\n" + "=" * 80)
        logger.info("IDS DETECTION SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Messages monitored: {summary['total_messages_monitored']}")
        logger.info(f"Anomalies detected: {summary['total_anomalies']}")
        logger.info(f"Current threat level: {summary['current_threat_level']}")
        logger.info("\nEvents by type:")
        for event_type, count in summary['events_by_type'].items():
            logger.info(f"  {event_type}: {count}")
        logger.info("\nEvents by severity:")
        for level, count in summary['events_by_level'].items():
            logger.info(f"  {level}: {count}")
        
        # Save log
        ids.save_detection_log('logs/ids_detection_log.json')
        ids.shutdown()