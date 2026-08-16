import pandas as pd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import sys

# Use non-interactive backend if --save is passed
if '--save' in sys.argv:
    plt.switch_backend('Agg')

def create_bar_chart_from_csv(csv_filename, save_plots):
    # Read the CSV file into a DataFrame
    df = pd.read_csv(csv_filename, header=None, names=['Order Type', 'Times', 'Executed Orders', 'AVL Tree Balances'])
    
    # Ensure the CSV has the necessary columns
    if 'Times' not in df.columns or 'Order Type' not in df.columns:
        raise ValueError("CSV file must contain 'orderType' and 'time' columns")
    
    # Extract data for the bar chart
    times = df['Times']
    orderTypes = df['Order Type']
    average_time = times.mean()
    trades_count = df['Executed Orders'].sum()
    balances_count = df['AVL Tree Balances'].sum()

    # Create a pie chart of the different order types
    print("Generating pie chart...")
    order_type_counts = orderTypes.value_counts()
    order_type_counts = order_type_counts[::-1]
    plt.figure(figsize=(8, 8))
    plt.pie(order_type_counts, labels=order_type_counts.index, autopct='%1.1f%%', startangle=0, colors=plt.cm.tab20.colors)
    plt.title('Distribution of Order Types')
    if save_plots:
        plt.savefig('./figures/OrderTypes.png')
        print("✓ Saved OrderTypes.png")
    else:
        plt.show()
    plt.close()

    # Create a histogram of the order latencies
    print("Generating latency histogram...")
    filtered_times = times[times <= 4000]
    plt.figure(figsize=(10, 6))
    plt.hist(filtered_times, bins=40, color='skyblue', edgecolor='black')
    plt.title(f'Orders by Latency Histogram - mean={average_time:.1f}ns ({1000000000/average_time:,.0f} orders/s)')
    plt.xlabel('Latency (ns)')
    plt.ylabel('Number of Orders')
    if save_plots:
        plt.savefig('./figures/LatencyHistogram.png')
        print("✓ Saved LatencyHistogram.png")
    else:
        plt.show()
    plt.close()
    
    # Exclude 'Market' and 'AddMarketLimit' order types
    print("Generating order type latencies...")
    excluded_order_types = ['Market', 'AddMarketLimit']
    filtered_df = df[~df['Order Type'].isin(excluded_order_types)]

    # Calculate mean, 15th, and 85th percentiles for each order type
    stats = filtered_df.groupby('Order Type')['Times'].agg(['mean', lambda x: x.quantile(0.15), lambda x: x.quantile(0.85)]).reset_index()
    stats.columns = ['Order Type', 'mean', '15th', '85th']
    stats['error_lower'] = stats['15th']
    stats['error_upper'] = stats['85th']
    stats = stats.sort_values(by='mean')

    # Create a bar chart with error bars for latency for each order type
    plt.figure(figsize=(12, 6))
    plt.bar(stats['Order Type'], stats['mean'], yerr=[stats['error_lower'], stats['error_upper']], capsize=5, color='skyblue', edgecolor='black')
    plt.title('Latency by Order Type')
    plt.xlabel('Order Type')
    plt.ylabel('Latency (ns)')
    plt.xticks(rotation=45)
    if save_plots:
        plt.savefig('./figures/OrderTypeLatencies.png', bbox_inches='tight')
        print("✓ Saved OrderTypeLatencies.png")
    else:
        plt.show()
    plt.close()

    # Filter for Market and AddMarketLimit order types
    print("Generating executed orders chart...")
    market_df = df[df['Order Type'].isin(['Market', 'AddMarketLimit'])]

    # Calculate mean for each number of executed orders
    stats = market_df.groupby('Executed Orders')['Times'].agg(['mean', 'count']).reset_index()
    stats.columns = ['Executed Orders', 'mean', 'count']
    stats_filtered = stats[stats['count'] >= 5]

    # Create a bar chart for latency for number of executed orders
    plt.figure(figsize=(12, 6))
    plt.bar(stats_filtered['Executed Orders'], stats_filtered['mean'], capsize=5, color='skyblue', edgecolor='black')
    plt.title('Latency by Number of Trades')
    plt.xlabel('Number of Trades per Order')
    plt.ylabel('Latency (ns)')
    if save_plots:
        plt.savefig('./figures/ExecutedOrders.png')
        print("✓ Saved ExecutedOrders.png")
    else:
        plt.show()
    plt.close()

    # Generate AVL Tree balances chart
    print("Generating AVL tree balances chart...")
    balance_df = df[df['AVL Tree Balances'] != 0]

    # Calculate mean for each number of AVL tree balances
    stats = balance_df.groupby('AVL Tree Balances')['Times'].agg(['mean', 'count']).reset_index()
    stats.columns = ['AVL Tree Balances', 'mean', 'count']
    stats_filtered = stats[stats['count'] >= 5]

    # Plot the bar chart for latency for number of AVL tree balances
    plt.figure(figsize=(12, 6))
    plt.bar(stats_filtered['AVL Tree Balances'], stats_filtered['mean'], capsize=5, color='skyblue', edgecolor='black')
    plt.title('Latency by Number of AVL Tree Balances')
    plt.xlabel('Number of AVL Tree Balances')
    plt.ylabel('Latency (ns)')
    if save_plots:
        plt.savefig('./figures/AVLTreeBalances.png')
        print("✓ Saved AVLTreeBalances.png")
    else:
        plt.show()
    plt.close()

    # Create figure and 3D axis
    print("Generating 3D chart...")
    fig = plt.figure(figsize=(10, 6))
    ax = fig.add_subplot(111, projection='3d')
    
    # Calculate mean for each count number
    stats = market_df.groupby(['Executed Orders', 'AVL Tree Balances'])['Times'].agg(['mean', 'count']).reset_index()
    stats.columns = ['Executed Orders', 'AVL Tree Balances', 'mean', 'count']
    stats_filtered = stats[stats['count'] >= 5]
    
    x = stats_filtered['Executed Orders']
    y = stats_filtered['AVL Tree Balances']
    z = stats_filtered['mean']
    x_flipped = x.max() - x

    # Create 3D bar chart for latency for number of orders executed and avl tree balances
    ax.bar3d(x_flipped, y, 0, 1, 1, z, color='skyblue')
    ax.set_xlabel('Number of Trades per Order')
    ax.set_ylabel('AVL Tree Balances')
    ax.set_zlabel('Time (ns)')
    ax.set_xticks([3, 13, 23, 33, 43, 53, 63, 73])
    ax.set_xticklabels([70, 60, 50, 40, 30, 20, 10, 0])
    plt.title('Latency by Number of Trades and AVL Tree Balances')
    if save_plots:
        plt.savefig('./figures/3D.png')
        print("✓ Saved 3D.png")
    else:
        plt.show()
    plt.close()
    
    print("\n✓ All visualizations complete!")


csv_filename = './order_processing_times.csv'
# Check if '--save' was passed in the terminal
save_plots = '--save' in sys.argv

print(f"Processing {csv_filename}...")
print(f"Save mode: {save_plots}\n")

create_bar_chart_from_csv(csv_filename, save_plots)
