import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json
import glob
import os
from scipy import stats
from typing import List, Dict, Tuple

# Set visualization style
sns.set_style("whitegrid")
sns.set_palette("husl")
plt.rcParams['figure.figsize'] = (14, 8)
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 12
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['xtick.labelsize'] = 10
plt.rcParams['ytick.labelsize'] = 10
plt.rcParams['legend.fontsize'] = 10

class ExperimentAnalyzer:
    """Comprehensive experiment analysis and visualization"""
    
    def __init__(self, experiment_dir: str):
        self.experiment_dir = experiment_dir
        self.results = []
        self.load_results()
    
    def load_results(self):
        """Load all experiment JSON files"""
        json_pattern = os.path.join(self.experiment_dir, "**/experiment_report_*.json")
        json_files = glob.glob(json_pattern, recursive=True)
        
        print(f"Found {len(json_files)} experiment reports in {self.experiment_dir}")
        
        for filepath in json_files:
            try:
                with open(filepath, 'r') as f:
                    data = json.load(f)
                    data['_filepath'] = filepath
                    self.results.append(data)
            except Exception as e:
                print(f"Error loading {filepath}: {e}")
        
        print(f"Successfully loaded {len(self.results)} experiments")
    
    def analyze_latency_degradation(self) -> pd.DataFrame:
        """Analyze latency degradation across all experiments"""
        
        print("\n" + "=" * 100)
        print("LATENCY DEGRADATION ANALYSIS")
        print("=" * 100)
        
        all_degradation_data = []
        
        for result in self.results:
            exp_name = result['metadata']['experiment_name']
            
            if 'baseline' not in result['phases']:
                continue
            
            baseline = result['phases']['baseline']['latency_stats']
            
            # Find attack phase
            attack_phase = None
            attack_type = None
            for phase_name, phase_data in result['phases'].items():
                if phase_name.startswith('attack_'):
                    attack_phase = phase_data
                    attack_type = phase_data.get('attack_type', 'unknown')
                    break
            
            if not attack_phase:
                continue
            
            attack_latency = attack_phase['latency_stats']
            attack_config = attack_phase.get('attack_config', {})
            attack_stats = attack_phase.get('attack_statistics', {})
            
            # Calculate degradation for each ID
            for can_id in baseline.keys():
                if can_id not in attack_latency:
                    continue
                
                bl = baseline[can_id]
                at = attack_latency[can_id]
                
                if not bl or not at:
                    continue
                
                degradation = {
                    'experiment': exp_name,
                    'attack_type': attack_type,
                    'can_id': can_id,
                    'attack_rate': attack_stats.get('average_rate', 0),
                    
                    'baseline_mean_ms': bl['mean_ms'],
                    'attack_mean_ms': at['mean_ms'],
                    'mean_increase_ms': at['mean_ms'] - bl['mean_ms'],
                    'mean_increase_pct': ((at['mean_ms'] - bl['mean_ms']) / bl['mean_ms']) * 100,
                    
                    'baseline_std_ms': bl['std_ms'],
                    'attack_std_ms': at['std_ms'],
                    
                    'baseline_p95_ms': bl['p95_ms'],
                    'attack_p95_ms': at['p95_ms'],
                    'p95_increase_ms': at['p95_ms'] - bl['p95_ms'],
                    'p95_increase_pct': ((at['p95_ms'] - bl['p95_ms']) / bl['p95_ms']) * 100,
                    
                    'baseline_p99_ms': bl['p99_ms'],
                    'attack_p99_ms': at['p99_ms'],
                    'p99_increase_ms': at['p99_ms'] - bl['p99_ms'],
                    'p99_increase_pct': ((at['p99_ms'] - bl['p99_ms']) / bl['p99_ms']) * 100,
                }
                
                # Add attack-specific parameters
                if attack_type == 'high_priority':
                    degradation['attack_id_min'] = attack_config.get('attack_id_min', 0)
                    degradation['attack_id_max'] = attack_config.get('attack_id_max', 0)
                elif attack_type == 'targeted':
                    degradation['target_id'] = attack_config.get('target_id', 0)
                    degradation['attack_multiplier'] = attack_config.get('attack_multiplier', 0)
                
                all_degradation_data.append(degradation)
        
        df = pd.DataFrame(all_degradation_data)
        
        if not df.empty:
            # Print summary statistics
            print("\nOverall Statistics:")
            print(f"Total measurements: {len(df)}")
            print(f"\nMean Latency Increase:")
            print(f"  Average: {df['mean_increase_pct'].mean():.2f}%")
            print(f"  Std Dev: {df['mean_increase_pct'].std():.2f}%")
            print(f"  Min: {df['mean_increase_pct'].min():.2f}%")
            print(f"  Max: {df['mean_increase_pct'].max():.2f}%")
            
            print(f"\nP95 Latency Increase:")
            print(f"  Average: {df['p95_increase_pct'].mean():.2f}%")
            print(f"  Std Dev: {df['p95_increase_pct'].std():.2f}%")
            print(f"  Min: {df['p95_increase_pct'].min():.2f}%")
            print(f"  Max: {df['p95_increase_pct'].max():.2f}%")
            
            # Group by attack type
            print("\nBy Attack Type:")
            grouped = df.groupby('attack_type')
            for attack_type, group in grouped:
                print(f"\n  {attack_type.upper()}:")
                print(f"    Mean increase: {group['mean_increase_pct'].mean():.2f}% ± {group['mean_increase_pct'].std():.2f}%")
                print(f"    P95 increase: {group['p95_increase_pct'].mean():.2f}% ± {group['p95_increase_pct'].std():.2f}%")
        
        return df
    
    def plot_latency_comparison_grid(self, df: pd.DataFrame, output_file: str):
        """Create grid of latency comparisons"""
        
        if df.empty:
            print("No data to plot")
            return
        
        # Group by experiment
        experiments = df['experiment'].unique()
        n_experiments = len(experiments)
        
        # Create grid
        n_cols = 2
        n_rows = (n_experiments + 1) // 2
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=(16, 4 * n_rows))
        axes = axes.flatten() if n_experiments > 1 else [axes]
        
        for idx, exp_name in enumerate(experiments):
            ax = axes[idx]
            exp_data = df[df['experiment'] == exp_name]
            
            can_ids = exp_data['can_id'].unique()
            x = np.arange(len(can_ids))
            width = 0.35
            
            baseline_means = []
            attack_means = []
            
            for can_id in can_ids:
                id_data = exp_data[exp_data['can_id'] == can_id].iloc[0]
                baseline_means.append(id_data['baseline_mean_ms'])
                attack_means.append(id_data['attack_mean_ms'])
            
            ax.bar(x - width/2, baseline_means, width, label='Baseline', alpha=0.8, color='green')
            ax.bar(x + width/2, attack_means, width, label='Under Attack', alpha=0.8, color='red')
            
            ax.set_xlabel('CAN ID')
            ax.set_ylabel('Mean Latency (ms)')
            ax.set_title(exp_name, fontsize=11)
            ax.set_xticks(x)
            ax.set_xticklabels(can_ids, rotation=45)
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        # Hide unused subplots
        for idx in range(n_experiments, len(axes)):
            axes[idx].axis('off')
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Saved plot: {output_file}")
        plt.close()
    
    def plot_attack_intensity_analysis(self, df: pd.DataFrame, output_file: str):
        """Plot attack intensity vs latency degradation"""
        
        if df.empty or 'attack_rate' not in df.columns:
            print("Insufficient data for intensity analysis")
            return
        
        # Filter to only data with valid attack rates
        df_filtered = df[df['attack_rate'] > 0]
        
        if df_filtered.empty:
            print("No valid attack rate data")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Group by attack rate and calculate averages
        rate_groups = df_filtered.groupby('attack_rate').agg({
            'mean_increase_pct': ['mean', 'std'],
            'p95_increase_pct': ['mean', 'std']
        }).reset_index()
        
        attack_rates = rate_groups['attack_rate'].values
        mean_increases = rate_groups['mean_increase_pct']['mean'].values
        mean_stds = rate_groups['mean_increase_pct']['std'].fillna(0).values
        p95_increases = rate_groups['p95_increase_pct']['mean'].values
        p95_stds = rate_groups['p95_increase_pct']['std'].fillna(0).values
        
        # Mean latency plot
        ax1.errorbar(attack_rates, mean_increases, yerr=mean_stds, 
                    marker='o', markersize=8, linewidth=2, capsize=5,
                    label='Mean Latency Increase', color='blue')
        
        # Fit polynomial trend
        if len(attack_rates) > 2:
            z = np.polyfit(attack_rates, mean_increases, 2)
            p = np.poly1d(z)
            x_smooth = np.linspace(attack_rates.min(), attack_rates.max(), 100)
            ax1.plot(x_smooth, p(x_smooth), '--', alpha=0.7, color='blue', label='Trend (polynomial)')
        
        ax1.set_xlabel('Attack Rate (msg/s)', fontsize=12)
        ax1.set_ylabel('Mean Latency Increase (%)', fontsize=12)
        ax1.set_title('Attack Intensity vs Mean Latency Degradation', fontsize=13, fontweight='bold')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # P95 latency plot
        ax2.errorbar(attack_rates, p95_increases, yerr=p95_stds,
                    marker='s', markersize=8, linewidth=2, capsize=5,
                    label='P95 Latency Increase', color='orange')
        
        if len(attack_rates) > 2:
            z = np.polyfit(attack_rates, p95_increases, 2)
            p = np.poly1d(z)
            ax2.plot(x_smooth, p(x_smooth), '--', alpha=0.7, color='orange', label='Trend (polynomial)')
        
        ax2.set_xlabel('Attack Rate (msg/s)', fontsize=12)
        ax2.set_ylabel('P95 Latency Increase (%)', fontsize=12)
        ax2.set_title('Attack Intensity vs P95 Latency Degradation', fontsize=13, fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Saved plot: {output_file}")
        plt.close()
    
    def plot_attack_type_comparison(self, df: pd.DataFrame, output_file: str):
        """Compare different attack types"""
        
        if df.empty or 'attack_type' not in df.columns:
            print("Insufficient data for attack type comparison")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
        
        # Prepare data for boxplot
        attack_types = df['attack_type'].unique()
        
        mean_data = [df[df['attack_type'] == at]['mean_increase_pct'].values 
                    for at in attack_types]
        p95_data = [df[df['attack_type'] == at]['p95_increase_pct'].values 
                   for at in attack_types]
        
        # Mean latency boxplot
        bp1 = ax1.boxplot(mean_data, labels=attack_types, patch_artist=True)
        for patch in bp1['boxes']:
            patch.set_facecolor('lightblue')
            patch.set_alpha(0.7)
        
        ax1.set_ylabel('Mean Latency Increase (%)', fontsize=12)
        ax1.set_title('Mean Latency Degradation by Attack Type', fontsize=13, fontweight='bold')
        ax1.grid(True, alpha=0.3, axis='y')
        plt.setp(ax1.xaxis.get_majorticklabels(), rotation=15)
        
        # P95 latency boxplot
        bp2 = ax2.boxplot(p95_data, labels=attack_types, patch_artist=True)
        for patch in bp2['boxes']:
            patch.set_facecolor('lightcoral')
            patch.set_alpha(0.7)
        
        ax2.set_ylabel('P95 Latency Increase (%)', fontsize=12)
        ax2.set_title('P95 Latency Degradation by Attack Type', fontsize=13, fontweight='bold')
        ax2.grid(True, alpha=0.3, axis='y')
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=15)
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Saved plot: {output_file}")
        plt.close()
    
    def plot_priority_impact(self, df: pd.DataFrame, output_file: str):
        """Analyze impact on different priority messages"""
        
        if df.empty:
            print("Insufficient data for priority analysis")
            return
        
        fig, ax = plt.subplots(figsize=(12, 7))
        
        # Group by CAN ID and calculate average degradation
        id_groups = df.groupby('can_id').agg({
            'mean_increase_pct': ['mean', 'std', 'count']
        }).reset_index()
        
        can_ids = id_groups['can_id'].values
        mean_increases = id_groups['mean_increase_pct']['mean'].values
        std_increases = id_groups['mean_increase_pct']['std'].fillna(0).values
        counts = id_groups['mean_increase_pct']['count'].values
        
        # Sort by CAN ID (lower ID = higher priority)
        sort_idx = np.argsort([int(id.replace('0x', ''), 16) for id in can_ids])
        can_ids = can_ids[sort_idx]
        mean_increases = mean_increases[sort_idx]
        std_increases = std_increases[sort_idx]
        
        x = np.arange(len(can_ids))
        
        bars = ax.bar(x, mean_increases, yerr=std_increases, capsize=5, 
                     alpha=0.7, color='steelblue', edgecolor='navy')
        
        # Color code by priority (lower ID = higher priority = green, higher ID = red)
        colors = plt.cm.RdYlGn_r(np.linspace(0.2, 0.8, len(can_ids)))
        for bar, color in zip(bars, colors):
            bar.set_color(color)
        
        ax.set_xlabel('CAN ID (Lower = Higher Priority)', fontsize=12)
        ax.set_ylabel('Average Mean Latency Increase (%)', fontsize=12)
        ax.set_title('Latency Degradation by Message Priority', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(can_ids, rotation=45)
        ax.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Saved plot: {output_file}")
        plt.close()
    
    def generate_latex_table(self, df: pd.DataFrame, output_file: str):
        """Generate LaTeX table for research paper"""
        
        if df.empty:
            print("No data for LaTeX table")
            return
        
        # Group by experiment and calculate statistics
        exp_groups = df.groupby('experiment').agg({
            'attack_rate': 'mean',
            'attack_type': 'first',
            'mean_increase_pct': ['mean', 'std'],
            'p95_increase_pct': ['mean', 'std'],
            'p99_increase_pct': ['mean', 'std']
        }).reset_index()
        
        latex_lines = []
        latex_lines.append("\\begin{table*}[htbp]")
        latex_lines.append("\\centering")
        latex_lines.append("\\caption{Latency Degradation Under Different Attack Scenarios}")
        latex_lines.append("\\label{tab:attack_results}")
        latex_lines.append("\\begin{tabular}{|l|l|r|r|r|r|}")
        latex_lines.append("\\hline")
        latex_lines.append("\\textbf{Experiment} & \\textbf{Attack Type} & \\textbf{Attack Rate} & \\textbf{Mean Latency} & \\textbf{P95 Latency} & \\textbf{P99 Latency} \\\\")
        latex_lines.append(" & & \\textbf{(msg/s)} & \\textbf{Increase (\\%)} & \\textbf{Increase (\\%)} & \\textbf{Increase (\\%)} \\\\")
        latex_lines.append("\\hline")
        
        for _, row in exp_groups.iterrows():
            exp_name = row['experiment']
            if len(exp_name) > 40:
                exp_name = exp_name[:37] + "..."
            
            attack_type = row['attack_type']['first']
            attack_rate = row['attack_rate']['mean']
            mean_inc = row['mean_increase_pct']['mean']
            mean_std = row['mean_increase_pct']['std']
            p95_inc = row['p95_increase_pct']['mean']
            p95_std = row['p95_increase_pct']['std']
            p99_inc = row['p99_increase_pct']['mean']
            p99_std = row['p99_increase_pct']['std']
            
            latex_lines.append(f"{exp_name} & {attack_type} & {attack_rate:.0f} & "
                             f"{mean_inc:.1f}$\\pm${mean_std:.1f} & "
                             f"{p95_inc:.1f}$\\pm${p95_std:.1f} & "
                             f"{p99_inc:.1f}$\\pm${p99_std:.1f} \\\\")
            latex_lines.append("\\hline")
        
        latex_lines.append("\\end{tabular}")
        latex_lines.append("\\end{table*}")
        
        latex_output = "\n".join(latex_lines)
        
        with open(output_file, 'w') as f:
            f.write(latex_output)
        
        print(f"\nLaTeX table saved to: {output_file}")
        print("\nLaTeX Table Preview:")
        print(latex_output)
    
    def generate_summary_report(self, df: pd.DataFrame, output_file: str):
        """Generate comprehensive text summary report"""
        
        lines = []
        lines.append("=" * 100)
        lines.append("COMPREHENSIVE EXPERIMENTAL ANALYSIS REPORT")
        lines.append("=" * 100)
        lines.append(f"Generated: {pd.Timestamp.now()}")
        lines.append(f"Experiment Directory: {self.experiment_dir}")
        lines.append(f"Total Experiments Analyzed: {len(self.results)}")
        lines.append("=" * 100)
        
        if df.empty:
            lines.append("\nNo latency degradation data available")
        else:
            lines.append("\n" + "-" * 100)
            lines.append("OVERALL STATISTICS")
            lines.append("-" * 100)
            lines.append(f"Total Measurements: {len(df)}")
            lines.append(f"Unique Experiments: {df['experiment'].nunique()}")
            lines.append(f"Unique Attack Types: {df['attack_type'].nunique()}")
            lines.append(f"Unique CAN IDs Tested: {df['can_id'].nunique()}")
            
            lines.append("\n" + "-" * 100)
            lines.append("LATENCY DEGRADATION SUMMARY")
            lines.append("-" * 100)
            
            lines.append("\nMean Latency Increase:")
            lines.append(f"  Average: {df['mean_increase_pct'].mean():.2f}%")
            lines.append(f"  Median: {df['mean_increase_pct'].median():.2f}%")
            lines.append(f"  Std Dev: {df['mean_increase_pct'].std():.2f}%")
            lines.append(f"  Min: {df['mean_increase_pct'].min():.2f}%")
            lines.append(f"  Max: {df['mean_increase_pct'].max():.2f}%")
            lines.append(f"  25th Percentile: {df['mean_increase_pct'].quantile(0.25):.2f}%")
            lines.append(f"  75th Percentile: {df['mean_increase_pct'].quantile(0.75):.2f}%")
            
            lines.append("\nP95 Latency Increase:")
            lines.append(f"  Average: {df['p95_increase_pct'].mean():.2f}%")
            lines.append(f"  Median: {df['p95_increase_pct'].median():.2f}%")
            lines.append(f"  Std Dev: {df['p95_increase_pct'].std():.2f}%")
            lines.append(f"  Min: {df['p95_increase_pct'].min():.2f}%")
            lines.append(f"  Max: {df['p95_increase_pct'].max():.2f}%")
            
            lines.append("\nP99 Latency Increase:")
            lines.append(f"  Average: {df['p99_increase_pct'].mean():.2f}%")
            lines.append(f"  Median: {df['p99_increase_pct'].median():.2f}%")
            lines.append(f"  Std Dev: {df['p99_increase_pct'].std():.2f}%")
            lines.append(f"  Min: {df['p99_increase_pct'].min():.2f}%")
            lines.append(f"  Max: {df['p99_increase_pct'].max():.2f}%")
            
            # Breakdown by attack type
            lines.append("\n" + "-" * 100)
            lines.append("BREAKDOWN BY ATTACK TYPE")
            lines.append("-" * 100)
            
            for attack_type in df['attack_type'].unique():
                at_df = df[df['attack_type'] == attack_type]
                lines.append(f"\n{attack_type.upper()}:")
                lines.append(f"  Measurements: {len(at_df)}")
                lines.append(f"  Mean Latency Increase: {at_df['mean_increase_pct'].mean():.2f}% ± {at_df['mean_increase_pct'].std():.2f}%")
                lines.append(f"  P95 Latency Increase: {at_df['p95_increase_pct'].mean():.2f}% ± {at_df['p95_increase_pct'].std():.2f}%")
                lines.append(f"  P99 Latency Increase: {at_df['p99_increase_pct'].mean():.2f}% ± {at_df['p99_increase_pct'].std():.2f}%")
            
            # Breakdown by CAN ID (priority)
            lines.append("\n" + "-" * 100)
            lines.append("BREAKDOWN BY CAN ID (PRIORITY)")
            lines.append("-" * 100)
            
            id_summary = df.groupby('can_id').agg({
                'mean_increase_pct': ['mean', 'std', 'min', 'max'],
                'p95_increase_pct': ['mean', 'std']
            }).round(2)
            
            lines.append("\n" + str(id_summary))
            
            # Statistical tests
            lines.append("\n" + "-" * 100)
            lines.append("STATISTICAL TESTS")
            lines.append("-" * 100)
            
            if df['attack_type'].nunique() > 1:
                attack_types = df['attack_type'].unique()
                if len(attack_types) >= 2:
                    # Perform ANOVA
                    groups = [df[df['attack_type'] == at]['mean_increase_pct'].values 
                             for at in attack_types]
                    f_stat, p_value = stats.f_oneway(*groups)
                    
                    lines.append(f"\nOne-Way ANOVA (Mean Latency Increase across attack types):")
                    lines.append(f"  F-statistic: {f_stat:.4f}")
                    lines.append(f"  p-value: {p_value:.6f}")
                    lines.append(f"  Significant: {'Yes' if p_value < 0.05 else 'No'} (α=0.05)")
        
        lines.append("\n" + "=" * 100)
        lines.append("END OF REPORT")
        lines.append("=" * 100)
        
        report_text = "\n".join(lines)
        
        with open(output_file, 'w') as f:
            f.write(report_text)
        
        print(f"\nSummary report saved to: {output_file}")
        print("\n" + report_text)
    
    def run_complete_analysis(self):
        """Run all analyses and generate all outputs"""
        
        print("\n" + "=" * 100)
        print("RUNNING COMPREHENSIVE ANALYSIS")
        print("=" * 100)
        
        # Analyze latency degradation
        df = self.analyze_latency_degradation()
        
        if df.empty:
            print("\nNo data available for analysis!")
            return
        
        # Save degradation data
        csv_file = os.path.join(self.experiment_dir, "latency_degradation_analysis.csv")
        df.to_csv(csv_file, index=False)
        print(f"\nDegradation data saved to: {csv_file}")
        
        # Generate all visualizations
        print("\nGenerating visualizations...")
        
        self.plot_latency_comparison_grid(
            df, 
            os.path.join(self.experiment_dir, "latency_comparison_grid.png")
        )
        
        self.plot_attack_intensity_analysis(
            df,
            os.path.join(self.experiment_dir, "attack_intensity_analysis.png")
        )
        
        self.plot_attack_type_comparison(
            df,
            os.path.join(self.experiment_dir, "attack_type_comparison.png")
        )
        
        self.plot_priority_impact(
            df,
            os.path.join(self.experiment_dir, "priority_impact_analysis.png")
        )
        
        # Generate LaTeX table
        self.generate_latex_table(
            df,
            os.path.join(self.experiment_dir, "results_table.tex")
        )
        
        # Generate summary report
        self.generate_summary_report(
            df,
            os.path.join(self.experiment_dir, "analysis_summary.txt")
        )
        
        print("\n" + "=" * 100)
        print("ANALYSIS COMPLETE")
        print("=" * 100)
        print(f"\nAll outputs saved to: {self.experiment_dir}")
        print("\nGenerated files:")
        print("  - latency_degradation_analysis.csv")
        print("  - latency_comparison_grid.png")
        print("  - attack_intensity_analysis.png")
        print("  - attack_type_comparison.png")
        print("  - priority_impact_analysis.png")
        print("  - results_table.tex")
        print("  - analysis_summary.txt")
        print("=" * 100)

def main():
    """Main analysis entry point"""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python comprehensive_analysis.py <experiment_directory>")
        print("\nExample:")
        print("  python comprehensive_analysis.py logs/exp1_high_priority_20260116_120000")
        sys.exit(1)
    
    experiment_dir = sys.argv[1]
    
    if not os.path.exists(experiment_dir):
        print(f"Error: Directory '{experiment_dir}' does not exist")
        sys.exit(1)
    
    # Run analysis
    analyzer = ExperimentAnalyzer(experiment_dir)
    analyzer.run_complete_analysis()

if __name__ == "__main__":
    main()