# File: ~/can_project/analyze_baseline.py

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
import re

def parse_candump_log(filename):
    """Parse candump log file with absolute timestamps"""
    data = []
    
    with open(filename, 'r') as f:
        for line in f:
            # Format: (timestamp) interface ID#data
            # Example: (1673695215.123456) vcan0 0C0#0011223344556677
            match = re.match(r'\((\d+\.\d+)\)\s+(\w+)\s+([0-9A-F]+)#([0-9A-F]*)', line)
            if match:
                timestamp = float(match.group(1))
                interface = match.group(2)
                can_id = int(match.group(3), 16)
                data_hex = match.group(4)
                
                data.append({
                    'timestamp': timestamp,
                    'interface': interface,
                    'can_id': can_id,
                    'data': data_hex,
                    'dlc': len(data_hex) // 2
                })
    
    return pd.DataFrame(data)

def analyze_baseline(df):
    """Analyze baseline traffic characteristics"""
    
    # Group by CAN ID
    grouped = df.groupby('can_id')
    
    print("=" * 80)
    print("BASELINE CAN TRAFFIC ANALYSIS")
    print("=" * 80)
    
    # Per-message statistics
    print("\nPer-Message Statistics:")
    print("-" * 80)
    print(f"{'CAN ID':<10} {'Count':<10} {'Period (ms)':<15} {'Std Dev (ms)':<15} {'Jitter (ms)':<15}")
    print("-" * 80)
    
    stats = []
    
    for can_id, group in grouped:
        count = len(group)
        
        # Calculate inter-arrival times
        timestamps = group['timestamp'].values
        if len(timestamps) > 1:
            inter_arrival = np.diff(timestamps) * 1000  # Convert to ms
            period_mean = np.mean(inter_arrival)
            period_std = np.std(inter_arrival)
            jitter_max = np.max(np.abs(inter_arrival - period_mean))
        else:
            period_mean = period_std = jitter_max = 0
        
        print(f"0x{can_id:03X}    {count:<10} {period_mean:<15.2f} {period_std:<15.2f} {jitter_max:<15.2f}")
        
        stats.append({
            'can_id': can_id,
            'count': count,
            'period_mean': period_mean,
            'period_std': period_std,
            'jitter_max': jitter_max
        })
    
    # Overall statistics
    print("\n" + "=" * 80)
    print("Overall Statistics:")
    print("-" * 80)
    total_messages = len(df)
    duration = df['timestamp'].max() - df['timestamp'].min()
    message_rate = total_messages / duration
    
    print(f"Total messages: {total_messages}")
    print(f"Duration: {duration:.2f} seconds")
    print(f"Message rate: {message_rate:.2f} msg/s")
    print(f"Unique IDs: {df['can_id'].nunique()}")
    
    # Calculate actual bus load
    # Assume 500 kbps bitrate
    bitrate = 500000
    total_bits = 0
    
    for _, row in df.iterrows():
        # 47 bits overhead + 8*DLC bits data + 20% stuffing
        frame_bits = (47 + 8 * row['dlc']) * 1.2
        total_bits += frame_bits
    
    bus_load = (total_bits / duration) / bitrate * 100
    print(f"Actual bus load: {bus_load:.2f}%")
    
    return pd.DataFrame(stats)

def plot_message_timeline(df, output_file='baseline_timeline.png'):
    """Plot message arrival timeline"""
    
    plt.figure(figsize=(14, 8))
    
    # Normalize timestamps to start at 0
    df['time_offset'] = df['timestamp'] - df['timestamp'].min()
    
    # Plot each CAN ID as a different row
    unique_ids = sorted(df['can_id'].unique())
    colors = plt.cm.tab20(np.linspace(0, 1, len(unique_ids)))
    
    for idx, can_id in enumerate(unique_ids):
        subset = df[df['can_id'] == can_id]
        plt.scatter(subset['time_offset'], [idx] * len(subset), 
                   c=[colors[idx]], label=f'0x{can_id:03X}', s=10, alpha=0.6)
    
    plt.xlabel('Time (seconds)', fontsize=12)
    plt.ylabel('CAN ID', fontsize=12)
    plt.title('Baseline CAN Message Timeline', fontsize=14, fontweight='bold')
    plt.yticks(range(len(unique_ids)), [f'0x{id:03X}' for id in unique_ids])
    plt.grid(True, alpha=0.3)
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300)
    print(f"\nTimeline plot saved to {output_file}")

if __name__ == "__main__":
    # Parse log file
    print("Parsing candump log...")
    df = parse_candump_log('logs/baseline_traffic.log')
    
    if df.empty:
        print("No data found in log file!")
    else:
        print(f"Loaded {len(df)} messages")
        
        # Analyze
        stats_df = analyze_baseline(df)
        
        # Save statistics
        stats_df.to_csv('logs/baseline_stats.csv', index=False)
        print(f"\nStatistics saved to logs/baseline_stats.csv")
        
        # Generate plots
        plot_message_timeline(df, 'logs/baseline_timeline.png')