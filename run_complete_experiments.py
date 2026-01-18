# File: ~/can_project/run_complete_experiments.py

import sys
import os
import time
import logging
from datetime import datetime

# Add project to path
sys.path.append('/home/claude/can_project')

from experiment_controller_enhanced import EnhancedExperimentController

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/campaign_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def pause_between_experiments(seconds: int = 10):
    """Pause with countdown between experiments"""
    logger.info(f"\nPausing for {seconds} seconds before next experiment...")
    for i in range(seconds, 0, -1):
        logger.info(f"  {i}...")
        time.sleep(1)
    logger.info("Resuming...\n")

def run_experiment_1_high_priority_flooding():
    """Experiment 1: High-Priority Flooding at Multiple Intensities"""
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 1: HIGH-PRIORITY FLOODING ATTACK")
    logger.info("Testing multiple attack intensities")
    logger.info("=" * 100)
    
    # Create output directory
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"logs/exp1_high_priority_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    # Test different attack rates
    attack_rates = [1000, 2000, 3000, 4000]
    
    for idx, rate in enumerate(attack_rates):
        logger.info(f"\n{'#' * 100}")
        logger.info(f"# TEST {idx + 1}/{len(attack_rates)}: Attack Rate = {rate} msg/s")
        logger.info(f"{'#' * 100}")
        
        test_output_dir = f"{output_dir}/test_rate_{rate}"
        os.makedirs(test_output_dir, exist_ok=True)
        
        controller = EnhancedExperimentController(interface='vcan0', output_dir=test_output_dir)
        
        try:
            controller.setup_experiment(
                name=f"High-Priority Flooding - {rate} msg/s",
                description=f"Testing high-priority flooding attack (ID 0x001-0x010) at {rate} msg/s"
            )
            
            # Baseline phase
            controller.run_baseline_phase(duration=30.0)
            
            pause_between_experiments(5)
            
            # Attack phase
            attack_config = {
                'attack_id_min': 0x001,
                'attack_id_max': 0x010,
                'message_rate': float(rate),
                'data_length': 8,
                'duration': 30.0,
                'burst_mode': False
            }
            
            controller.run_attack_phase(
                attack_type='high_priority',
                attack_config=attack_config,
                duration=30.0
            )
            
            pause_between_experiments(5)
            
            # Recovery phase
            controller.run_recovery_phase(duration=20.0)
            
            # Generate report
            report_file = controller.generate_comprehensive_report()
            logger.info(f"Test {idx + 1} complete. Report: {report_file}")
            
        except Exception as e:
            logger.error(f"Error in test {idx + 1}: {e}", exc_info=True)
        finally:
            controller.cleanup()
        
        if idx < len(attack_rates) - 1:
            pause_between_experiments(10)
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 1 COMPLETE")
    logger.info(f"Results saved to: {output_dir}")
    logger.info("=" * 100)
    
    return output_dir

def run_experiment_2_random_id_flooding():
    """Experiment 2: Random ID Flooding with Different Distributions"""
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 2: RANDOM ID FLOODING ATTACK")
    logger.info("Testing different ID distributions")
    logger.info("=" * 100)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"logs/exp2_random_id_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    distributions = ['uniform', 'normal', 'exponential']
    
    for idx, distribution in enumerate(distributions):
        logger.info(f"\n{'#' * 100}")
        logger.info(f"# TEST {idx + 1}/{len(distributions)}: Distribution = {distribution}")
        logger.info(f"{'#' * 100}")
        
        test_output_dir = f"{output_dir}/test_dist_{distribution}"
        os.makedirs(test_output_dir, exist_ok=True)
        
        controller = EnhancedExperimentController(interface='vcan0', output_dir=test_output_dir)
        
        try:
            controller.setup_experiment(
                name=f"Random ID Flooding - {distribution} distribution",
                description=f"Testing random ID flooding with {distribution} distribution at 3000 msg/s"
            )
            
            # Baseline phase
            controller.run_baseline_phase(duration=30.0)
            
            pause_between_experiments(5)
            
            # Attack phase
            attack_config = {
                'id_min': 0x000,
                'id_max': 0x7FF,
                'message_rate': 3000.0,
                'data_length': 8,
                'duration': 30.0,
                'distribution': distribution
            }
            
            controller.run_attack_phase(
                attack_type='random_id',
                attack_config=attack_config,
                duration=30.0
            )
            
            pause_between_experiments(5)
            
            # Recovery phase
            controller.run_recovery_phase(duration=20.0)
            
            # Generate report
            report_file = controller.generate_comprehensive_report()
            logger.info(f"Test {idx + 1} complete. Report: {report_file}")
            
        except Exception as e:
            logger.error(f"Error in test {idx + 1}: {e}", exc_info=True)
        finally:
            controller.cleanup()
        
        if idx < len(distributions) - 1:
            pause_between_experiments(10)
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 2 COMPLETE")
    logger.info(f"Results saved to: {output_dir}")
    logger.info("=" * 100)
    
    return output_dir

def run_experiment_3_targeted_attack():
    """Experiment 3: Targeted Priority Attack with Different Multipliers"""
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 3: TARGETED PRIORITY ATTACK")
    logger.info("Testing different attack multipliers")
    logger.info("=" * 100)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"logs/exp3_targeted_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    multipliers = [2.0, 5.0, 10.0, 20.0]
    
    for idx, multiplier in enumerate(multipliers):
        logger.info(f"\n{'#' * 100}")
        logger.info(f"# TEST {idx + 1}/{len(multipliers)}: Multiplier = {multiplier}x")
        logger.info(f"{'#' * 100}")
        
        test_output_dir = f"{output_dir}/test_mult_{int(multiplier)}"
        os.makedirs(test_output_dir, exist_ok=True)
        
        controller = EnhancedExperimentController(interface='vcan0', output_dir=test_output_dir)
        
        try:
            controller.setup_experiment(
                name=f"Targeted Attack - {multiplier}x multiplier",
                description=f"Targeting ID 0x100 (Brake Pressure) with {multiplier}x attack multiplier"
            )
            
            # Baseline phase
            controller.run_baseline_phase(duration=30.0)
            
            pause_between_experiments(5)
            
            # Attack phase
            attack_config = {
                'target_id': 0x100,
                'attack_id_offset': -16,
                'target_period_ms': 10.0,
                'attack_multiplier': multiplier,
                'data_length': 8,
                'duration': 30.0
            }
            
            controller.run_attack_phase(
                attack_type='targeted',
                attack_config=attack_config,
                duration=30.0
            )
            
            pause_between_experiments(5)
            
            # Recovery phase
            controller.run_recovery_phase(duration=20.0)
            
            # Generate report
            report_file = controller.generate_comprehensive_report()
            logger.info(f"Test {idx + 1} complete. Report: {report_file}")
            
        except Exception as e:
            logger.error(f"Error in test {idx + 1}: {e}", exc_info=True)
        finally:
            controller.cleanup()
        
        if idx < len(multipliers) - 1:
            pause_between_experiments(10)
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 3 COMPLETE")
    logger.info(f"Results saved to: {output_dir}")
    logger.info("=" * 100)
    
    return output_dir

def run_experiment_4_burst_attack():
    """Experiment 4: Burst Flooding Attack"""
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 4: BURST FLOODING ATTACK")
    logger.info("Testing intermittent high-intensity bursts")
    logger.info("=" * 100)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"logs/exp4_burst_{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    
    controller = EnhancedExperimentController(interface='vcan0', output_dir=output_dir)
    
    try:
        controller.setup_experiment(
            name="Burst Flooding Attack",
            description="Intermittent burst attacks: 200ms bursts every 1 second at 5000 msg/s"
        )
        
        # Baseline phase
        controller.run_baseline_phase(duration=30.0)
        
        pause_between_experiments(5)
        
        # Attack phase
        attack_config = {
            'attack_id_min': 0x001,
            'attack_id_max': 0x010,
            'message_rate': 5000.0,
            'data_length': 8,
            'duration': 45.0,
            'burst_mode': True,
            'burst_duration': 0.2,
            'burst_interval': 1.0
        }
        
        controller.run_attack_phase(
            attack_type='high_priority',
            attack_config=attack_config,
            duration=45.0
        )
        
        pause_between_experiments(5)
        
        # Recovery phase
        controller.run_recovery_phase(duration=30.0)
        
        # Generate report
        report_file = controller.generate_comprehensive_report()
        logger.info(f"Experiment complete. Report: {report_file}")
        
    except Exception as e:
        logger.error(f"Error in experiment: {e}", exc_info=True)
    finally:
        controller.cleanup()
    
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENT 4 COMPLETE")
    logger.info(f"Results saved to: {output_dir}")
    logger.info("=" * 100)
    
    return output_dir

def main():
    """Run complete experimental campaign"""
    
    logger.info("=" * 100)
    logger.info("COMPREHENSIVE CAN BUS SECURITY EXPERIMENTAL CAMPAIGN")
    logger.info("=" * 100)
    logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 100)
    
    campaign_start = time.time()
    
    # Store all experiment directories
    experiment_dirs = []
    
    try:
        # Experiment 1
        exp1_dir = run_experiment_1_high_priority_flooding()
        experiment_dirs.append(('Experiment 1: High-Priority Flooding', exp1_dir))
        pause_between_experiments(15)
        
        # Experiment 2
        exp2_dir = run_experiment_2_random_id_flooding()
        experiment_dirs.append(('Experiment 2: Random ID Flooding', exp2_dir))
        pause_between_experiments(15)
        
        # Experiment 3
        exp3_dir = run_experiment_3_targeted_attack()
        experiment_dirs.append(('Experiment 3: Targeted Attack', exp3_dir))
        pause_between_experiments(15)
        
        # Experiment 4
        exp4_dir = run_experiment_4_burst_attack()
        experiment_dirs.append(('Experiment 4: Burst Attack', exp4_dir))
        
    except KeyboardInterrupt:
        logger.info("\n\nExperimental campaign interrupted by user")
    except Exception as e:
        logger.error(f"\n\nFatal error in experimental campaign: {e}", exc_info=True)
    
    campaign_duration = time.time() - campaign_start
    
    # Final summary
    logger.info("\n" + "=" * 100)
    logger.info("EXPERIMENTAL CAMPAIGN COMPLETE")
    logger.info("=" * 100)
    logger.info(f"Total Duration: {campaign_duration / 60:.1f} minutes")
    logger.info(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("\nExperiment Results:")
    for name, directory in experiment_dirs:
        logger.info(f"  {name}")
        logger.info(f"    Directory: {directory}")
    logger.info("\nNext Steps:")
    logger.info("  1. Run analysis on each experiment directory:")
    for name, directory in experiment_dirs:
        logger.info(f"     python analyze_experiments.py {directory}")
    logger.info("=" * 100)

if __name__ == "__main__":
    main()