# Max-Cut / Min-Flow

This program finds the maximum flow and a minimum cut in a directed flow network. The network is stored as an adjacency matrix: `graph[u][v]` is the capacity of the edge from `u` to `v`, and `0` means there is no edge.

The implementation is Ford–Fulkerson. It keeps sending flow along unused source-to-target paths until none remain. The leftover reachable vertices then determine the cut.

## Files

| Path | Purpose |
|---|---|
| `ford_fulkerson.py` | Algorithm, cycle check, tests, and a small demo on the class graph |
| `starter/ford_fulkerson.py` | Empty starter version of the same file |
| `test_graphs.py` | Two larger sample networks, `GRAPH_A` and `GRAPH_B` |

## How the code works

`ford_fulkerson(graph, source, target)` is the entry point. It returns `(max_flow, cut)`.

1. `is_acyclic(graph)` runs Kahn's algorithm. Vertices with in-degree 0 are removed one by one. If any vertices remain, the graph has a cycle and the function raises `ValueError`.
2. `deep_copy(graph)` builds the residual graph. The original matrix is left unchanged.
3. `find_augmenting_path(...)` searches the residual graph for a path from source to target. It remembers every vertex already visited in that search, so a dead end is not retried and a back edge cannot make the recursion loop.
4. `bottleneck(residual, path)` returns the smallest residual capacity on that path.
5. `saturate(residual, path, flow)` subtracts that amount from each forward edge and adds it to each back edge.
6. The bottlenecks are added up. That sum is the maximum flow.
7. `reachable(residual, source)` collects every vertex the source can still reach. That set is `S`.
8. `cut_edges(graph, reachable_set)` returns the original edges that leave `S`. Those edges are the minimum cut, and their capacities add up to the maximum flow.

On the built-in class graph, the result is a maximum flow of 20 and the cut `A->B`, `A->E`, `D->E`.

## Run it

Python 3 is enough. There are no extra packages.

```bash
python3 ford_fulkerson.py
