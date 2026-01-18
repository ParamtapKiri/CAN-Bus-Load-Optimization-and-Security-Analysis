import can
import time
import threading
import logging
import json
import os
from datetime import datetime
from typing import Optional, Dict, List
from enum import Enum

# Import all necessary modules
import sys
sys.path.append('/home/claude/can_project')

from baseline_traffic import BaselineCANSystem
from latency_measurement import LatencyMeasurementSystem
from attack_high_priority import HighPriorityFloodingAttack, AttackConfiguration
from attack_random_id import RandomIDFloodingAttack, RandomFloodConfig
from attack_targeted import TargetedPriorityAttack, TargetedAttackConfig
from data_collector import CANDataCollector

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ExperimentPhase(Enum):
    """Experiment phases"""
    BASELINE = "baseline"
    ATTACK = "attack"
    RECOVERY = "recovery"

class EnhancedExperimentController:
    """Enhanced experiment controller with comprehensive data collection"""
    
    def __init__(self, interface: str = 'vcan0', output_dir: str = 'logs'):
        self.interface = interface
        self.output_dir = output_dir
        
        # Ensure output directory exists
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize CAN bus
        self.bus = can.interface.Bus(channel=interface, bustype='socketcan')
        
        # Initialize components
        self.baseline_system = BaselineCANSystem(interface=interface)
        self.latency_system = LatencyMeasurementSystem(interface=interface)
        self.data_collector = CANDataCollector(interface=interface)
        
        # Attack instance
        self.current_attack = None
        
        # Experiment metadata
        self.experiment_name = ""
        self.experiment_description = ""
        self.experiment_start_time = 0
        self.current_phase = None
        
        # Results storage
        self.results = {
            'metadata': {},
            'phases': {}
        }
    
    def setup_experiment(self, name: str, description: str = ""):
        """Setup experiment metadata"""
        self.experiment_name = name
        self.experiment_description = description
        self.experiment_start_time = time.time()
        
        self.results['metadata'] = {
            'experiment_name': name,
            'description': description,
            'timestamp': datetime.now().isoformat(),
            'interface': self.interface,
            'bitrate': 500000,
            'start_time': self.experiment_start_time
        }
        
        logger.info("=" * 100)
        logger.info(f"EXPERIMENT: {name}")
        logger.info("=" * 100)
        logger.info(f"Description: {description}")
        logger.info(f"Output directory: {self.output_dir}")
        logger.info("=" * 100)
    
    def run_baseline_phase(self, duration: float = 60.0):
        """Run baseline phase with comprehensive data collection"""
        logger.info("\n" + "=" * 100)
        logger.info("PHASE: BASELINE (No Attack)")
        logger.info("=" * 100)
        
        self.current_phase = ExperimentPhase.BASELINE
        phase_start = time.time()
        
        # Initialize systems
        self.baseline_system.initialize()
        self.latency_system.initialize()
        self.data_collector.initialize()
        
        # Calculate theoretical load
        theoretical_load = self.baseline_system.calculate_theoretical_load()
        
        # Start all systems
        self.baseline_system.start()
        self.latency_system.start_receiver()
        self.data_collector.start_collection()
        
        # Probe configuration
        probe_ids = [0x0C0, 0x100, 0x200, 0x500, 0x700]
        probes_per_second = 10
        probe_interval = 1.0 / (probes_per_second * len(probe_ids))
        
        logger.info(f"Running baseline for {duration} seconds...")
        logger.info(f"Probe IDs: {[f'0x{id:03X}' for id in probe_ids]}")
        logger.info(f"Theoretical bus load: {theoretical_load:.2f}%")
        
        # Run for specified duration
        baseline_end = time.time() + duration
        probe_sequence = 0
        
        while time.time() < baseline_end:
            for probe_id in probe_ids:
                self.latency_system.send_probe_message(probe_id, probe_sequence)
                probe_sequence += 1
                time.sleep(probe_interval)
        
        # Stop systems
        self.baseline_system.stop()
        self.data_collector.stop_collection()
        
        # Collect results
        phase_duration = time.time() - phase_start
        
        # Get latency statistics
        baseline_latency_stats = {}
        for probe_id in probe_ids:
            stats = self.latency_system.get_statistics(probe_id)
            if stats:
                baseline_latency_stats[f'0x{probe_id:03X}'] = stats
        
        # Get data collection statistics
        collection_stats = self.data_collector.get_statistics()
        
        # Store phase results
        self.results['phases']['baseline'] = {
            'duration': phase_duration,
            'theoretical_load': theoretical_load,
            'latency_stats': baseline_latency_stats,
            'collection_stats': collection_stats,
            'probe_ids': [f'0x{id:03X}' for id in probe_ids]
        }
        
        # Save data files
        baseline_prefix = f"{self.output_dir}/baseline"
        self.latency_system.save_records(f"{baseline_prefix}_latency.csv")
        self.data_collector.save_to_csv(f"{baseline_prefix}_traffic.csv")
        
        # Print summary
        logger.info("\n" + "-" * 100)
        logger.info("BASELINE PHASE SUMMARY")
        logger.info("-" * 100)
        logger.info(f"Duration: {phase_duration:.2f}s")
        logger.info(f"Theoretical load: {theoretical_load:.2f}%")
        logger.info(f"Messages collected: {collection_stats['total_messages']}")
        logger.info(f"Actual message rate: {collection_stats['message_rate']:.1f} msg/s")
        logger.info("\nLatency Statistics:")
        for can_id, stats in baseline_latency_stats.items():
            logger.info(f"  {can_id}: mean={stats['mean_ms']:.3f}ms, "
                       f"std={stats['std_ms']:.3f}ms, "
                       f"p95={stats['p95_ms']:.3f}ms, "
                       f"p99={stats['p99_ms']:.3f}ms")
        logger.info("-" * 100)
        
        # Clear for next phase
        self.latency_system.latency_records.clear()
        self.latency_system.pending_messages.clear()
        self.data_collector.clear_data()
    
    def run_attack_phase(self, attack_type: str, attack_config: dict, duration: float = 60.0):
        """Run attack phase with comprehensive monitoring"""
        logger.info("\n" + "=" * 100)
        logger.info(f"PHASE: ATTACK ({attack_type.upper()})")
        logger.info("=" * 100)
        
        self.current_phase = ExperimentPhase.ATTACK
        phase_start = time.time()
        
        # Restart baseline traffic
        self.baseline_system.initialize()
        self.baseline_system.start()
        
        # Restart data collection
        self.data_collector.start_collection()
        
        # Create attack based on type
        if attack_type == 'high_priority':
            config = AttackConfiguration(**attack_config)
            self.current_attack = HighPriorityFloodingAttack(self.bus, config)
            logger.info(f"Attack: High-Priority Flooding")
            logger.info(f"  ID Range: 0x{config.attack_id_min:03X} - 0x{config.attack_id_max:03X}")
            logger.info(f"  Target Rate: {config.message_rate:.1f} msg/s")
            
        elif attack_type == 'random_id':
            config = RandomFloodConfig(**attack_config)
            self.current_attack = RandomIDFloodingAttack(self.bus, config)
            logger.info(f"Attack: Random ID Flooding")
            logger.info(f"  ID Range: 0x{config.id_min:03X} - 0x{config.id_max:03X}")
            logger.info(f"  Distribution: {config.distribution}")
            logger.info(f"  Target Rate: {config.message_rate:.1f} msg/s")
            
        elif attack_type == 'targeted':
            config = TargetedAttackConfig(**attack_config)
            self.current_attack = TargetedPriorityAttack(self.bus, config)
            logger.info(f"Attack: Targeted Priority Attack")
            logger.info(f"  Target ID: 0x{config.target_id:03X}")
            logger.info(f"  Attack Multiplier: {config.attack_multiplier}x")
            
        else:
            raise ValueError(f"Unknown attack type: {attack_type}")
        
        # Start attack
        logger.info(f"\nStarting attack for {duration} seconds...")
        self.current_attack.start()
        
        # Continue sending probe messages
        probe_ids = [0x0C0, 0x100, 0x200, 0x500, 0x700]
        probes_per_second = 10
        probe_interval = 1.0 / (probes_per_second * len(probe_ids))
        
        attack_end = time.time() + duration
        probe_sequence = 100000  # Different range from baseline
        
        # Progress reporting
        last_report = time.time()
        report_interval = 10.0  # Report every 10 seconds
        
        while time.time() < attack_end:
            # Send probes
            for probe_id in probe_ids:
                self.latency_system.send_probe_message(probe_id, probe_sequence)
                probe_sequence += 1
                time.sleep(probe_interval)
            
            # Periodic progress report
            if time.time() - last_report >= report_interval:
                elapsed = time.time() - phase_start
                remaining = duration - elapsed
                logger.info(f"Attack progress: {elapsed:.0f}s elapsed, {remaining:.0f}s remaining")
                last_report = time.time()
        
        # Stop attack and baseline
        self.current_attack.stop()
        self.baseline_system.stop()
        self.data_collector.stop_collection()
        
        # Collect results
        phase_duration = time.time() - phase_start
        attack_stats = self.current_attack.get_statistics()
        
        # Get latency statistics
        attack_latency_stats = {}
        for probe_id in probe_ids:
            stats = self.latency_system.get_statistics(probe_id)
            if stats:
                attack_latency_stats[f'0x{probe_id:03X}'] = stats
        
        # Get collection statistics
        collection_stats = self.data_collector.get_statistics()
        
        # Store results
        self.results['phases'][f'attack_{attack_type}'] = {
            'attack_type': attack_type,
            'duration': phase_duration,
            'attack_config': attack_config,
            'attack_statistics': attack_stats,
            'latency_stats': attack_latency_stats,
            'collection_stats': collection_stats,
            'probe_ids': [f'0x{id:03X}' for id in probe_ids]
        }
        
        # Save data files
        attack_prefix = f"{self.output_dir}/attack_{attack_type}"
        self.latency_system.save_records(f"{attack_prefix}_latency.csv")
        self.data_collector.save_to_csv(f"{attack_prefix}_traffic.csv")
        
        # Print summary
        logger.info("\n" + "-" * 100)
        logger.info("ATTACK PHASE SUMMARY")
        logger.info("-" * 100)
        logger.info(f"Duration: {phase_duration:.2f}s")
        logger.info(f"\nAttack Statistics:")
        for key, value in attack_stats.items():
            logger.info(f"  {key}: {value}")
        logger.info(f"\nCollection Statistics:")
        logger.info(f"  Total messages: {collection_stats['total_messages']}")
        logger.info(f"  Message rate: {collection_stats['message_rate']:.1f} msg/s")
        logger.info("\nLatency Statistics:")
        for can_id, stats in attack_latency_stats.items():
            logger.info(f"  {can_id}: mean={stats['mean_ms']:.3f}ms, "
                       f"std={stats['std_ms']:.3f}ms, "
                       f"p95={stats['p95_ms']:.3f}ms, "
                       f"p99={stats['p99_ms']:.3f}ms")
        logger.info("-" * 100)
        
        # Clear for next phase
        self.latency_system.latency_records.clear()
        self.latency_system.pending_messages.clear()
        self.data_collector.clear_data()
    
    def run_recovery_phase(self, duration: float = 30.0):
        """Run recovery phase after attack"""
        logger.info("\n" + "=" * 100)
        logger.info("PHASE: RECOVERY (Post-Attack)")
        logger.info("=" * 100)
        
        self.current_phase = ExperimentPhase.RECOVERY
        phase_start = time.time()
        
        # Restart only baseline traffic (no attack)
        self.baseline_system.initialize()
        self.baseline_system.start()
        self.data_collector.start_collection()
        
        # Probe configuration
        probe_ids = [0x0C0, 0x100, 0x200, 0x500, 0x700]
        probes_per_second = 10
        probe_interval = 1.0 / (probes_per_second * len(probe_ids))
        
        logger.info(f"Running recovery phase for {duration} seconds...")
        
        recovery_end = time.time() + duration
        probe_sequence = 200000  # Different range
        
        while time.time() < recovery_end:
            for probe_id in probe_ids:
                self.latency_system.send_probe_message(probe_id, probe_sequence)
                probe_sequence += 1
                time.sleep(probe_interval)
        
        # Stop systems
        self.baseline_system.stop()
        self.data_collector.stop_collection()
        
        # Collect results
        phase_duration = time.time() - phase_start
        
        recovery_latency_stats = {}
        for probe_id in probe_ids:
            stats = self.latency_system.get_statistics(probe_id)
            if stats:
                recovery_latency_stats[f'0x{probe_id:03X}'] = stats
        
        collection_stats = self.data_collector.get_statistics()
        
        # Store results
        self.results['phases']['recovery'] = {
            'duration': phase_duration,
            'latency_stats': recovery_latency_stats,
            'collection_stats': collection_stats
        }
        
        # Save data
        recovery_prefix = f"{self.output_dir}/recovery"
        self.latency_system.save_records(f"{recovery_prefix}_latency.csv")
        self.data_collector.save_to_csv(f"{recovery_prefix}_traffic.csv")
        
        logger.info("\n" + "-" * 100)
        logger.info("RECOVERY PHASE SUMMARY")
        logger.info("-" * 100)
        logger.info(f"Duration: {phase_duration:.2f}s")
        logger.info("\nLatency Statistics:")
        for can_id, stats in recovery_latency_stats.items():
            logger.info(f"  {can_id}: mean={stats['mean_ms']:.3f}ms, "
                       f"p95={stats['p95_ms']:.3f}ms")
        logger.info("-" * 100)
    
    def generate_comprehensive_report(self):
        """Generate comprehensive experiment report"""
        logger.info("\n" + "=" * 100)
        logger.info("GENERATING COMPREHENSIVE REPORT")
        logger.info("=" * 100)
        
        # Calculate overall metrics
        total_duration = time.time() - self.experiment_start_time
        self.results['metadata']['total_duration'] = total_duration
        
        # Save JSON report
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = f"{self.output_dir}/experiment_report_{timestamp}.json"
        
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        logger.info(f"Report saved to: {report_file}")
        
        # Print comparative analysis
        logger.info("\n" + "=" * 100)
        logger.info("COMPARATIVE ANALYSIS")
        logger.info("=" * 100)
        
        if 'baseline' in self.results['phases']:
            baseline = self.results['phases']['baseline']
            
            logger.info("\n--- BASELINE METRICS ---")
            logger.info(f"Theoretical Load: {baseline['theoretical_load']:.2f}%")
            logger.info(f"Messages Collected: {baseline['collection_stats']['total_messages']}")
            logger.info(f"Message Rate: {baseline['collection_stats']['message_rate']:.1f} msg/s")
            
            baseline_latency = baseline['latency_stats']
            
            # Compare with each attack phase
            for phase_name, phase_data in self.results['phases'].items():
                if phase_name.startswith('attack_'):
                    logger.info(f"\n--- {phase_name.upper()} COMPARISON ---")
                    attack_latency = phase_data['latency_stats']
                    
                    logger.info("\nLatency Degradation:")
                    for can_id in baseline_latency.keys():
                        if can_id in attack_latency:
                            bl = baseline_latency[can_id]
                            at = attack_latency[can_id]
                            
                            mean_increase = ((at['mean_ms'] - bl['mean_ms']) / bl['mean_ms']) * 100
                            p95_increase = ((at['p95_ms'] - bl['p95_ms']) / bl['p95_ms']) * 100
                            p99_increase = ((at['p99_ms'] - bl['p99_ms']) / bl['p99_ms']) * 100
                            
                            logger.info(f"  {can_id}:")
                            logger.info(f"    Mean: {bl['mean_ms']:.3f}ms → {at['mean_ms']:.3f}ms "
                                      f"({mean_increase:+.1f}%)")
                            logger.info(f"    P95:  {bl['p95_ms']:.3f}ms → {at['p95_ms']:.3f}ms "
                                      f"({p95_increase:+.1f}%)")
                            logger.info(f"    P99:  {bl['p99_ms']:.3f}ms → {at['p99_ms']:.3f}ms "
                                      f"({p99_increase:+.1f}%)")
                    
                    # Bus load comparison
                    logger.info(f"\nBus Load:")
                    logger.info(f"  Attack message rate: {phase_data['attack_statistics'].get('average_rate', 0):.1f} msg/s")
                    logger.info(f"  Total message rate: {phase_data['collection_stats']['message_rate']:.1f} msg/s")
                    logger.info(f"  Increase: {((phase_data['collection_stats']['message_rate'] - baseline['collection_stats']['message_rate']) / baseline['collection_stats']['message_rate'] * 100):+.1f}%")
            
            # Recovery analysis
            if 'recovery' in self.results['phases']:
                logger.info("\n--- RECOVERY ANALYSIS ---")
                recovery = self.results['phases']['recovery']
                recovery_latency = recovery['latency_stats']
                
                logger.info("\nLatency Recovery:")
                for can_id in baseline_latency.keys():
                    if can_id in recovery_latency:
                        bl = baseline_latency[can_id]
                        rc = recovery_latency[can_id]
                        
                        mean_diff = ((rc['mean_ms'] - bl['mean_ms']) / bl['mean_ms']) * 100
                        
                        logger.info(f"  {can_id}: {rc['mean_ms']:.3f}ms "
                                  f"({mean_diff:+.1f}% from baseline)")
        
        logger.info("\n" + "=" * 100)
        logger.info("REPORT GENERATION COMPLETE")
        logger.info("=" * 100)
        
        return report_file
    
    def cleanup(self):
        """Cleanup all resources"""
        logger.info("\nCleaning up experiment...")
        
        if self.current_attack:
            try:
                self.current_attack.stop()
            except:
                pass
        
        try:
            self.baseline_system.stop()
        except:
            pass
        
        try:
            self.latency_system.shutdown()
        except:
            pass
        
        try:
            self.data_collector.shutdown()
        except:
            pass
        
        try:
            self.bus.shutdown()
        except:
            pass
        
        logger.info("Cleanup complete")