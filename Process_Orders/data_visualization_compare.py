import pandas as pd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import sys
import os

# Use non-interactive backend if --save is passed
if '--save' in sys.argv:
    plt.switch_backend('Agg')

def load_csv(csv_filename):
    """Load and return a labeled dataframe"""
    df = pd.read_csv(csv_filename, header=None, names=['Order Type', 'Times', 'Executed Orders', 'Tree Balances'])
    return df

def create_comparison_plots(csv_file1, csv_file2, label1, label2, save_plots):
    """Create comparative plots for two CSV files with synchronized axis ranges"""
    
    print(f"Loading {csv_file1} as '{label1}'...")
    df1 = load_csv(csv_file1)
    
    print(f"Loading {csv_file2} as '{label2}'...")
    df2 = load_csv(csv_file2)
    
    # Verify columns
    for df in [df1, df2]:
        if 'Times' not in df.columns or 'Order Type' not in df.columns:
            raise ValueError("CSV file must contain 'Order Type' and 'Times' columns")
    
    # ==================== PIE CHART COMPARISON ====================
    print("Generating pie charts...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))
    
    order_counts1 = df1['Order Type'].value_counts()
    order_counts2 = df2['Order Type'].value_counts()
    
    ax1.pie(order_counts1, labels=order_counts1.index, autopct='%1.1f%%', startangle=0, colors=plt.cm.tab20.colors)
    ax1.set_title(f'Order Types - {label1}')
    
    ax2.pie(order_counts2, labels=order_counts2.index, autopct='%1.1f%%', startangle=0, colors=plt.cm.tab20.colors)
    ax2.set_title(f'Order Types - {label2}')
    
    if save_plots:
        plt.savefig('./figures/Comparison_OrderTypes.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_OrderTypes.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== LATENCY HISTOGRAM COMPARISON ====================
    print("Generating latency histograms...")
    times1 = df1['Times']
    times2 = df2['Times']
    avg_time1 = times1.mean()
    avg_time2 = times2.mean()
    
    filtered_times1 = times1[times1 <= 4000]
    filtered_times2 = times2[times2 <= 4000]
    
    # Calculate shared axis ranges
    min_time = min(filtered_times1.min(), filtered_times2.min())
    max_time = max(filtered_times1.max(), filtered_times2.max())
    max_count = max(
        pd.cut(filtered_times1, bins=40).value_counts().max(),
        pd.cut(filtered_times2, bins=40).value_counts().max()
    )
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    ax1.hist(filtered_times1, bins=40, color='skyblue', edgecolor='black', alpha=0.7, range=(min_time, max_time))
    ax1.set_title(f'{label1} - mean={avg_time1:.1f}ns ({1000000000/avg_time1:,.0f} orders/s)')
    ax1.set_xlabel('Latency (ns)')
    ax1.set_ylabel('Number of Orders')
    ax1.set_ylim(0, max_count * 1.1)
    
    ax2.hist(filtered_times2, bins=40, color='lightcoral', edgecolor='black', alpha=0.7, range=(min_time, max_time))
    ax2.set_title(f'{label2} - mean={avg_time2:.1f}ns ({1000000000/avg_time2:,.0f} orders/s)')
    ax2.set_xlabel('Latency (ns)')
    ax2.set_ylabel('Number of Orders')
    ax2.set_ylim(0, max_count * 1.1)
    
    if save_plots:
        plt.savefig('./figures/Comparison_LatencyHistogram.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_LatencyHistogram.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== LATENCY HISTOGRAM OVERLAY ====================
    print("Generating overlaid latency histogram...")
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.hist(filtered_times1, bins=40, color='skyblue', edgecolor='black', alpha=0.5, label=label1, range=(min_time, max_time))
    ax.hist(filtered_times2, bins=40, color='lightcoral', edgecolor='black', alpha=0.5, label=label2, range=(min_time, max_time))
    ax.set_title('Latency Histogram Comparison (Overlaid)')
    ax.set_xlabel('Latency (ns)')
    ax.set_ylabel('Number of Orders')
    ax.legend()
    ax.set_ylim(0, max_count * 1.1)
    
    if save_plots:
        plt.savefig('./figures/Comparison_LatencyHistogramOverlay.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_LatencyHistogramOverlay.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== ORDER TYPE LATENCIES COMPARISON ====================
    print("Generating order type latencies comparison...")
    excluded_order_types = ['Market', 'AddMarketLimit']
    filtered_df1 = df1[~df1['Order Type'].isin(excluded_order_types)]
    filtered_df2 = df2[~df2['Order Type'].isin(excluded_order_types)]
    
    stats1 = filtered_df1.groupby('Order Type')['Times'].agg(['mean', lambda x: x.quantile(0.15), lambda x: x.quantile(0.85)]).reset_index()
    stats1.columns = ['Order Type', 'mean', '15th', '85th']
    stats1['error_lower'] = stats1['15th']
    stats1['error_upper'] = stats1['85th']
    stats1 = stats1.sort_values(by='mean')
    
    stats2 = filtered_df2.groupby('Order Type')['Times'].agg(['mean', lambda x: x.quantile(0.15), lambda x: x.quantile(0.85)]).reset_index()
    stats2.columns = ['Order Type', 'mean', '15th', '85th']
    stats2['error_lower'] = stats2['15th']
    stats2['error_upper'] = stats2['85th']
    stats2 = stats2.sort_values(by='mean')
    
    # Calculate shared y-axis range
    max_latency1 = (stats1['mean'] + stats1['error_upper']).max()
    max_latency2 = (stats2['mean'] + stats2['error_upper']).max()
    max_latency = max(max_latency1, max_latency2) * 1.15
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    ax1.bar(stats1['Order Type'], stats1['mean'], 
            yerr=[stats1['error_lower'], stats1['error_upper']], 
            capsize=5, color='skyblue', edgecolor='black')
    ax1.set_title(f'Latency by Order Type - {label1}')
    ax1.set_xlabel('Order Type')
    ax1.set_ylabel('Latency (ns)')
    ax1.tick_params(axis='x', rotation=45)
    ax1.set_ylim(0, max_latency)
    
    ax2.bar(stats2['Order Type'], stats2['mean'], 
            yerr=[stats2['error_lower'], stats2['error_upper']], 
            capsize=5, color='lightcoral', edgecolor='black')
    ax2.set_title(f'Latency by Order Type - {label2}')
    ax2.set_xlabel('Order Type')
    ax2.set_ylabel('Latency (ns)')
    ax2.tick_params(axis='x', rotation=45)
    ax2.set_ylim(0, max_latency)
    
    plt.tight_layout()
    
    if save_plots:
        plt.savefig('./figures/Comparison_OrderTypeLatencies.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_OrderTypeLatencies.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== EXECUTED ORDERS COMPARISON ====================
    print("Generating executed orders comparison...")
    market_df1 = df1[df1['Order Type'].isin(['Market', 'AddMarketLimit'])]
    market_df2 = df2[df2['Order Type'].isin(['Market', 'AddMarketLimit'])]
    
    stats1 = market_df1.groupby('Executed Orders')['Times'].agg(['mean', 'count']).reset_index()
    stats1.columns = ['Executed Orders', 'mean', 'count']
    stats1_filtered = stats1[stats1['count'] >= 5]
    
    stats2 = market_df2.groupby('Executed Orders')['Times'].agg(['mean', 'count']).reset_index()
    stats2.columns = ['Executed Orders', 'mean', 'count']
    stats2_filtered = stats2[stats2['count'] >= 5]
    
    # Calculate shared y-axis range
    max_latency1 = stats1_filtered['mean'].max() if len(stats1_filtered) > 0 else 0
    max_latency2 = stats2_filtered['mean'].max() if len(stats2_filtered) > 0 else 0
    max_latency = max(max_latency1, max_latency2) * 1.15
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    if len(stats1_filtered) > 0:
        ax1.bar(stats1_filtered['Executed Orders'], stats1_filtered['mean'], 
                capsize=5, color='skyblue', edgecolor='black')
    ax1.set_title(f'Latency by Number of Trades - {label1}')
    ax1.set_xlabel('Number of Trades per Order')
    ax1.set_ylabel('Latency (ns)')
    ax1.set_ylim(0, max_latency)
    
    if len(stats2_filtered) > 0:
        ax2.bar(stats2_filtered['Executed Orders'], stats2_filtered['mean'], 
                capsize=5, color='lightcoral', edgecolor='black')
    ax2.set_title(f'Latency by Number of Trades - {label2}')
    ax2.set_xlabel('Number of Trades per Order')
    ax2.set_ylabel('Latency (ns)')
    ax2.set_ylim(0, max_latency)
    
    plt.tight_layout()
    
    if save_plots:
        plt.savefig('./figures/Comparison_ExecutedOrders.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_ExecutedOrders.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== TREE BALANCES COMPARISON ====================
    print("Generating tree balances comparison...")
    balance_df1 = df1[df1['Tree Balances'] != 0]
    balance_df2 = df2[df2['Tree Balances'] != 0]
    
    stats1 = balance_df1.groupby('Tree Balances')['Times'].agg(['mean', 'count']).reset_index()
    stats1.columns = ['Tree Balances', 'mean', 'count']
    stats1_filtered = stats1[stats1['count'] >= 5]
    
    stats2 = balance_df2.groupby('Tree Balances')['Times'].agg(['mean', 'count']).reset_index()
    stats2.columns = ['Tree Balances', 'mean', 'count']
    stats2_filtered = stats2[stats2['count'] >= 5]
    
    # Calculate shared y-axis range
    max_latency1 = stats1_filtered['mean'].max() if len(stats1_filtered) > 0 else 0
    max_latency2 = stats2_filtered['mean'].max() if len(stats2_filtered) > 0 else 0
    max_latency = max(max_latency1, max_latency2) * 1.15
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    if len(stats1_filtered) > 0:
        ax1.bar(stats1_filtered['Tree Balances'], stats1_filtered['mean'], 
                capsize=5, color='skyblue', edgecolor='black')
    ax1.set_title(f'Latency by Number of Tree Balances - {label1}')
    ax1.set_xlabel('Number of Tree Balances')
    ax1.set_ylabel('Latency (ns)')
    ax1.set_ylim(0, max_latency)
    
    if len(stats2_filtered) > 0:
        ax2.bar(stats2_filtered['Tree Balances'], stats2_filtered['mean'], 
                capsize=5, color='lightcoral', edgecolor='black')
    ax2.set_title(f'Latency by Number of Tree Balances - {label2}')
    ax2.set_xlabel('Number of Tree Balances')
    ax2.set_ylabel('Latency (ns)')
    ax2.set_ylim(0, max_latency)
    
    plt.tight_layout()
    
    if save_plots:
        plt.savefig('./figures/Comparison_TreeBalances.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_TreeBalances.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== 3D COMPARISON ====================
    print("Generating 3D charts...")
    
    # 3D for first file
    fig = plt.figure(figsize=(12, 6))
    ax = fig.add_subplot(111, projection='3d')
    
    stats1 = market_df1.groupby(['Executed Orders', 'Tree Balances'])['Times'].agg(['mean', 'count']).reset_index()
    stats1.columns = ['Executed Orders', 'Tree Balances', 'mean', 'count']
    stats1_filtered = stats1[stats1['count'] >= 5]
    
    if len(stats1_filtered) > 0:
        x1 = stats1_filtered['Executed Orders'].values
        y1 = stats1_filtered['Tree Balances'].values
        z1 = stats1_filtered['mean'].values
        x1_flipped = x1.max() - x1
        
        ax.bar3d(x1_flipped, y1, 0, 1, 1, z1, color='skyblue', alpha=0.7)
    
    ax.set_xlabel('Number of Trades per Order')
    ax.set_ylabel('Tree Balances')
    ax.set_zlabel('Time (ns)')
    ax.set_xticks([3, 13, 23, 33, 43, 53, 63, 73])
    ax.set_xticklabels([70, 60, 50, 40, 30, 20, 10, 0])
    ax.set_title(f'Latency by Trades and Tree Balances - {label1}')
    
    if save_plots:
        plt.savefig('./figures/Comparison_3D_Dataset1.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_3D_Dataset1.png")
    else:
        plt.show()
    plt.close()
    
    # 3D for second file
    fig = plt.figure(figsize=(12, 6))
    ax = fig.add_subplot(111, projection='3d')
    
    stats2 = market_df2.groupby(['Executed Orders', 'Tree Balances'])['Times'].agg(['mean', 'count']).reset_index()
    stats2.columns = ['Executed Orders', 'Tree Balances', 'mean', 'count']
    stats2_filtered = stats2[stats2['count'] >= 5]
    
    if len(stats2_filtered) > 0:
        x2 = stats2_filtered['Executed Orders'].values
        y2 = stats2_filtered['Tree Balances'].values
        z2 = stats2_filtered['mean'].values
        x2_flipped = x2.max() - x2
        
        ax.bar3d(x2_flipped, y2, 0, 1, 1, z2, color='lightcoral', alpha=0.7)
    
    ax.set_xlabel('Number of Trades per Order')
    ax.set_ylabel('Tree Balances')
    ax.set_zlabel('Time (ns)')
    ax.set_xticks([3, 13, 23, 33, 43, 53, 63, 73])
    ax.set_xticklabels([70, 60, 50, 40, 30, 20, 10, 0])
    ax.set_title(f'Latency by Trades and Tree Balances - {label2}')
    
    if save_plots:
        plt.savefig('./figures/Comparison_3D_Dataset2.png', bbox_inches='tight', dpi=150)
        print("✓ Saved Comparison_3D_Dataset2.png")
    else:
        plt.show()
    plt.close()
    
    # ==================== SUMMARY STATISTICS ====================
    print("\n" + "="*60)
    print("PERFORMANCE COMPARISON SUMMARY")
    print("="*60)
    print(f"\n{label1}:")
    print(f"  Total Orders: {len(df1):,}")
    print(f"  Average Latency: {avg_time1:.2f} ns")
    print(f"  Throughput: {1000000000/avg_time1:,.0f} orders/sec")
    print(f"  Total Tree Balances: {df1['Tree Balances'].sum():,}")
    
    print(f"\n{label2}:")
    print(f"  Total Orders: {len(df2):,}")
    print(f"  Average Latency: {avg_time2:.2f} ns")
    print(f"  Throughput: {1000000000/avg_time2:,.0f} orders/sec")
    print(f"  Total Tree Balances: {df2['Tree Balances'].sum():,}")
    
    improvement = ((avg_time1 - avg_time2) / avg_time1) * 100
    print(f"\nLatency Improvement: {improvement:+.2f}%")
    print("="*60 + "\n")
    
    print("✓ All comparative visualizations complete!")


def main():
    """Main entry point"""
    if len(sys.argv) < 3:
        print("Usage: python3 data_visualization_compare.py <csv_file1> <csv_file2> [--save]")
        print("\nExample:")
        print("  python3 data_visualization_compare.py avl_results.csv scapegoat_results.csv --save")
        sys.exit(1)
    
    csv_file1 = sys.argv[1]
    csv_file2 = sys.argv[2]
    save_plots = '--save' in sys.argv
    
    # Verify files exist
    if not os.path.exists(csv_file1):
        print(f"Error: {csv_file1} not found")
        sys.exit(1)
    if not os.path.exists(csv_file2):
        print(f"Error: {csv_file2} not found")
        sys.exit(1)
    
    # Extract labels from filenames
    label1 = os.path.splitext(os.path.basename(csv_file1))[0]
    label2 = os.path.splitext(os.path.basename(csv_file2))[0]
    
    # Create figures directory if saving
    if save_plots and not os.path.exists('./figures'):
        os.makedirs('./figures')
        print("Created ./figures directory\n")
    
    print(f"CSV File 1: {csv_file1} (labeled as '{label1}')")
    print(f"CSV File 2: {csv_file2} (labeled as '{label2}')")
    print(f"Save mode: {save_plots}\n")
    
    create_comparison_plots(csv_file1, csv_file2, label1, label2, save_plots)


if __name__ == "__main__":
    main()
