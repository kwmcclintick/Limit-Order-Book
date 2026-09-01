# Motivation for Branch
This branch is branched off of the `scapegoat` branch. See `main` for the original implementation.

## Issue: stringstream
`processOrdersFromFile` parsed every line with `std::istringstream`, which allocates a
copy of the line into the stream's internal buffer, then extracts each field through
locale-aware, virtually-dispatched `operator>>` calls. On a hot per-order path, that
allocation and formatting overhead dominates the actual work of parsing a handful of
integers and a bool per line.

## Solution: string view
Replaced `std::istringstream` with a lightweight `LineParser` built on `std::string_view`
and `std::from_chars`. Tokens are returned as views into the original line buffer (no
copy), and integers are parsed directly from the character range with no locale or
stream-state overhead. The order-type dispatch map was also switched to be keyed on
`std::string_view`, so the type lookup no longer allocates a temporary `std::string`
per line either.

## Results
Hardware counters were gathered on an Ubuntu VM using
`perf stat -e branches,cycles,instructions,cache-misses,page-faults,r02C5 ./LimitOrderBook`,
where `r02C5` is `BR_MISP_RETIRED.INDIRECT_CALL`: the exact count of indirect calls that
caused a pipeline stall.

Allocation data was collected with `heaptrack ./LimitOrderBook`.

### Stringstream results (scapegoat branch)
```bash
Time taken to process orders: 5912 milliseconds
 Performance counter stats for './LimitOrderBook':
    25,353,135,495      cycles                                                                
    43,243,324,590      instructions                                                          
        14,920,503      cache-misses                                                          
               520      page-faults                                                           
     9,147,341,047      branches                                                              
         2,171,716      r02C5      

       5.946757691 seconds time elapsed
       3.929528000 seconds user
       1.986750000 seconds sys
```

```bash
calls to allocation functions: 9,651,605 (863292/s)
temporary memory allocations: 1,514,542 (135468/s)
peak heap memory consumption: 1.33M
peak RSS (including heaptrack overhead): 7.17M
```

### Stringview results (this branch)
```bash
Time taken to process orders: 2105 milliseconds
 Performance counter stats for './LimitOrderBook':
     8,676,469,692      cycles                                                                
    17,070,244,669      instructions                                                          
         7,105,210      cache-misses                                                          
               551      page-faults                                                           
     3,627,366,923      branches   
            73,457      r02C5   

       2.124511566 seconds time elapsed
       1.907902000 seconds user
       0.190489000 seconds sys
```

```bash
calls to allocation functions: 4,654,685 (1058364/s)
temporary memory allocations: 257,299 (58503/s)
peak heap memory consumption: 1.32M
peak RSS (including heaptrack overhead): 7.19M
```

### Comparison

| Metric | stringstream | string_view | Change |
|---|---|---|---|
| Wall time | 5912 ms | 2105 ms | **2.81x faster** (64.4% reduction) |
| Cycles | 25,353,135,495 | 8,676,469,692 | **2.92x fewer** (65.8% reduction) |
| Instructions | 43,243,324,590 | 17,070,244,669 | **2.53x fewer** (60.5% reduction) |
| Cache-misses | 14,920,503 | 7,105,210 | **2.10x fewer** (52.4% reduction) |
| Branches | 9,147,341,047 | 3,627,366,923 | **2.52x fewer** (60.3% reduction) |
| Mispredicted indirect calls (r02C5) | 2,171,716 | 73,457 | **29.6x fewer** (96.6% reduction) |
| User time | 3.930 s | 1.908 s | **2.06x faster** (51.4% reduction) |
| Sys time | 1.987 s | 0.190 s | **10.43x faster** (90.4% reduction) |
| Page-faults | 520 | 551 | +6.0% (negligible) |
| IPC (instructions/cycle) | 1.71 | 1.97 | +15.3% |
| Allocation calls (heaptrack) | 9,651,605 | 4,654,685 | **2.07x fewer** (51.8% reduction) |
| Temporary allocations (heaptrack) | 1,514,542 | 257,299 | **5.89x fewer** (83.0% reduction) |
| Peak heap consumption | 1.33M | 1.32M | ~unchanged |
| Peak RSS | 7.17M | 7.19M | ~unchanged |

### Analysis
Removing `istringstream` cut wall-clock time by nearly 3x and roughly tracked the drop
in cycles and instructions, confirming the parsing overhead was CPU-bound rather than
I/O-bound. The most striking timing change is **sys time**, which dropped by over 90% —
`istringstream` construction repeatedly triggers heap allocation for its internal
buffer, and those allocations were driving a large number of kernel-mediated
`malloc`/`brk`/`mmap` calls under the hood. Eliminating per-line allocation removes
almost all of that kernel-side cost, which shows up here as a near-total collapse in
sys time relative to user time.

The heaptrack data confirms this directly. Total allocation-function calls dropped by
roughly half, but **temporary allocations dropped by 5.9x** (1,514,542 → 257,299) — this
is the more telling number, since temporaries are short-lived buffers allocated and
immediately freed, exactly the pattern `istringstream` produces per line (internal
buffer setup/teardown) and `std::string orderType` produces per lookup. `LineParser`
and the `string_view`-keyed dispatch map eliminate almost all of that churn, since
tokens are just pointers into the already-allocated line buffer. Notably, peak heap
consumption and peak RSS are essentially unchanged between branches — the allocations
being removed were never large, just extremely frequent, which is consistent with
allocation *count* and *sys time* dropping sharply while memory *footprint* does not.

The branch and indirect-call counters point at a second, previously invisible source
of overhead: dispatch cost. Total branches dropped 2.52x, roughly in line with the
overall instruction reduction, since fewer character-by-character locale/facet checks
means fewer conditional branches overall. But the standout is
**mispredicted indirect calls, which dropped 29.6x** (2,171,716 → 73,457). `istringstream`
extraction resolves formatting behavior through virtual facet dispatch
(`num_get`, `ctype`, `numpunct`) for every single field on every line — each of
these is an indirect call through a vtable, and the specific facet resolved can vary
enough (or simply exceed the CPU's indirect branch predictor capacity given the call
volume) that a meaningful fraction mispredict, stalling the pipeline. The `LineParser`
path replaces all of that with ordinary direct calls and inline character comparisons,
which the branch predictor handles far more reliably. This misprediction cost is a
significant, previously hidden contributor to both the instruction-cycle gap and the
sys-time overhead, since a mispredicted indirect call flushes the pipeline and can
trigger the kind of cache and TLB pressure that shows up as extra kernel-side cost
under a busy allocator.

The drop in cache-misses (52%) is consistent with `string_view`-based parsing operating
directly on the already-resident line buffer instead of dereferencing through a
separately-allocated stream buffer, locale/facet objects, and their vtables — all of
which cost extra cache lines to touch, and whose indirection is exactly what the
r02C5 counter is now showing us the cost of. The rise in IPC (1.71 → 1.97) shows the
remaining instructions are also being executed more efficiently — fewer mispredicted
indirect branches means fewer pipeline flushes and less time spent waiting on memory.

Page-faults are essentially unchanged (arguably a hair higher, ~6%, likely noise from
run-to-run variance) — expected, since page-fault count is driven mostly by the
process's overall memory footprint (input file mapping, executable data segments) not
by heap churn from small, freed-quickly allocations, which the heaptrack peak-memory
figures corroborate.

**Bottom line:** the `string_view`/`from_chars` parser removes `istringstream`'s
allocation and locale overhead from the hot path, yielding a ~2.8x wall-clock speedup.
The heaptrack and indirect-call data narrow down *why*: a 5.9x drop in temporary
allocations explains the collapse in sys time, and a 29.6x drop in mispredicted
indirect calls — the fingerprint of virtual facet dispatch inside `istringstream`'s
formatted extraction — explains a large share of the remaining cycle and cache-miss
reduction on the user-time side.
