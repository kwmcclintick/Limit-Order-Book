# Motivation for Branch

See `main` for original implementation. The author mused:

> Another key factor affecting latency was the number of AVL tree rebalances required after each order. This occurred when a limit/stop/stop limit order was added at a new price level, an order was canceled leaving the price level empty, or, most commonly, when a market or market limit order triggered multiple stop orders. Over the test, there were 252,504 AVL tree rebalances. The figure above shows that each tree rebalance significantly increased latency, averaging 2500ns per additional tree rebalance.

Further:

> This limit order book can handle over 1.4 million orders per second by utilizing an architecture focused on efficient data structures to support high-frequency trading (HFT). The results suggest that the number of orders per second could be further increased by reducing the number of required AVL tree rebalances. Additionally, using a faster CPU should also significantly improve performance.

Given this, I reasoned I should look for a way to batch re-balances. What's the point of rebalancing the tree for reads if the next 1,000 operations are going to be writes?

# Scapegoat Trees

Enter [Scapegoat trees](https://people.csail.mit.edu/rivest/pubs/GR93.pdf)

## Latency Advantages: Scapegoat Tree vs. AVL Tree
A scapegoat tree can have lower overall latency than an AVL tree both because of how it rebalances and how often, given this bursty write workload.

Even if both trees trigger a rebalance the same number of times, the scapegoat tree benefits from better hardware memory efficiency and simpler node structures.

## 1. Sequential Memory vs. Pointer Hopping

* Scapegoat Tree: When a subtree is rebuilt, it is flattened into a sequential array in memory and then rebuilt into a perfectly balanced tree. This sequential layout is highly friendly to CPU cache prefetching. The hardware can read the data very fast.
* AVL Tree: Rebalancing relies on pointer rotations. The nodes remain scattered across different locations in heap memory. When the tree changes pointers during rotations, the CPU often experiences "cache misses," which slows down performance.

## 2. Zero Memory Allocation Overhead

* Scapegoat Tree: Rebuilding a subtree is done in-place using the existing node objects. No new memory is allocated, and no memory is deleted. It simply rearranges the existing pointers.
* AVL Tree: While rotations are also in-place, the strict balance requirements of an AVL tree often lead to complex pointer updates across multiple parent and child connections, which increases CPU cycle overhead.

## 3. Lighter Node Structure

* Scapegoat Tree: Nodes only need to store the standard left child, right child, and key/value data. They do not store any balance metadata.
* AVL Tree: Every single node must store its current height or balance factor.
* The Latency Impact: Because scapegoat nodes are smaller, more nodes can fit into the CPU cache at the same time. This speeds up both the search phase and the rebalancing phase.

------------------------------
## Summary of the Mechanism
When an AVL tree rebalances, it performs precise, piecemeal pointer updates on scattered memory. When a Scapegoat tree rebalances, it performs a bulk, linear sweep over a block of nodes, capitalizing on modern CPU architecture designed for fast sequential data processing.
Would you like to see a code block showing how a scapegoat tree implements this in-place rebuild, or should we look at how to export this markdown file to your machine?




# Results 

I extended the authors original visualizations to facilitate comparisons. I ran `main` first, saved the resulting `csv`, then switched to this branch and ran again with the Scapegoat implementation in place of the AVL.

I ran for `alpha` values of `0.51,0.6,0.7,0.8,0.9,0.99` and found that `0.7` gave the best improvement for this dataset. This middle-value's effectiveness shows that it's crucial to tune this parameter to the workload to balance the costs of the tree being unbalanced and rebalancing too often.


<img src="./figures/Comparison_LatencyHistogram.png" alt="Order Latency Histogram" width="600"/>


<img src="./figures/Comparison_OrderTypeLatencies.png" alt="Latency by Order Type" width="600"/>


<img src="./figures/Comparison_ExecutedOrders.png" alt="Executed Orders" width="600"/>


<img src="./figures/Comparison_TreeBalances.png" alt="Latency by AVL Tree Balances" width="600"/>


<img src="./figures/Comparison_3D_Dataset1.png" alt="3D AVL Plot" width="600"/>
<img src="./figures/Comparison_3D_Dataset2.png" alt="3D Scapegoat Plot" width="600"/>


### Next Steps

1. Google benchmark for more consistent timing results. Caching and cpu state introduce variablity to results that could outpace latency improvements at this fine-tuning stage
2. Cross-validation of alpha choice to avoid over-fitting to training set workload

