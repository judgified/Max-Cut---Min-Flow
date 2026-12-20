"""Week 11 starter: Ford-Fulkerson, maximum flow and minimum cut.

A flow network is a directed acyclic graph stored as an adjacency matrix:
graph[u][v] is the CAPACITY of the edge from u to v, and 0 means there is no
edge. One vertex is the source (no incoming edges) and one is the target (no
outgoing edges). The method, as in class on 11/4 and 11/6:

    1. make a working copy of the matrix, the RESIDUAL graph;
    2. while the residual graph has a path from source to target
       (an AUGMENTING PATH):
           find the weakest edge on the path,
           SATURATE the path: subtract that flow from every forward edge
           and add it to every back edge;
           an edge whose capacity drops to 0 is gone;
    3. the vertices still reachable from the source are the set S, everything
       else is T. The edges of the ORIGINAL graph that go from S to T are the
       minimum cut, and their capacities add up to the maximum flow.

Read everything above the line "YOUR CODE STARTS HERE" before you write
anything. The functions below the line are yours. Every function that
returns a value has exactly one return.
"""

# Vertex names for the class example, so printed answers are readable.
NAMES = ["S", "A", "B", "C", "D", "E", "F", "T"]

# The class-style example: 8 vertices, source S = 0, target T = 7.
# Row u, column v holds the capacity of the edge u -> v (0 = no edge).
CLASS_GRAPH = [
    # S   A   B   C   D   E   F   T
    [0, 40, 0, 0, 40, 0, 0, 0],  # S -> A (40), S -> D (40)
    [0, 0, 5, 0, 0, 5, 0, 0],  # A -> B (5), A -> E (5)
    [0, 0, 0, 5, 0, 0, 0, 0],  # B -> C (5)
    [0, 0, 0, 0, 0, 0, 0, 15],  # C -> T (15)
    [0, 0, 0, 0, 0, 10, 0, 0],  # D -> E (10)
    [0, 0, 0, 10, 0, 0, 5, 0],  # E -> C (10), E -> F (5)
    [0, 0, 0, 0, 0, 0, 0, 15],  # F -> T (15)
    [0, 0, 0, 0, 0, 0, 0, 0],  # T has no outgoing edges
]

# A tiny second example: two disjoint routes from 0 to 3.
DIAMOND = [
    [0, 3, 2, 0],  # 0 -> 1 (3), 0 -> 2 (2)
    [0, 0, 0, 2],  # 1 -> 3 (2)
    [0, 0, 0, 3],  # 2 -> 3 (3)
    [0, 0, 0, 0],
]

# =====================================================================
# YOUR CODE STARTS HERE
# =====================================================================
# =====================================================================
# Part A: the building blocks, then ford_fulkerson itself.
# Part B: is_acyclic and your own tests for it.
# =====================================================================


def deep_copy(matrix: list[list[int]]) -> list[list[int]]:
    """Return a new matrix with the same numbers as matrix, sharing no memory.

    Write it by hand: allocate an n x n matrix of zeros, then copy element by
    element with two nested loops. Do not use the copy module here. (In
    production code you would, and the 11/6 class explains why a plain
    `residual = graph` is not a copy at all.)
    """
    n = len(matrix)
    copy = []
    for _ in range(n):
        copy.append([0] * n)
    for u in range(n):
        for v in range(n):
            copy[u][v] = matrix[u][v]
    return copy


def find_augmenting_path(residual, current, target, path_so_far, visited=None):
    """Return a list of vertices from current to target, or None if no path.

    path_so_far holds the vertices already on the path, not including current.
    Recursion, as on 11/4: if there is a path from current to the target, then
    one of current's neighbors has a path to the target. A neighbor is a vertex
    v with residual[current][v] > 0.

    Never put a vertex on the path twice. Back edges make u -> v and v -> u
    both exist in the residual graph, so without this rule your recursion can
    bounce between two vertices forever.

    Warning: on a graph with over 100 vertices this search can become very
    slow (minutes, not seconds), even though it is correct. The cause: a
    vertex can be reached by many different routes, and if the search only
    remembers the vertices on its CURRENT path, every time it reaches a dead
    end it forgets what it learned and tries the same dead ends again by the
    next route. The number of routes grows exponentially with the size of the
    graph. Small graphs hide the problem; the large test graph does not.
    """
    # Never shrunk on backtracking, so a dead end is not explored twice.
    if visited is None:
        visited = set(path_so_far)
    visited.add(current)
    result = None
    if current == target:
        result = path_so_far + [current]
    else:
        v = 0
        while result is None and v < len(residual):
            if residual[current][v] > 0 and v not in visited:
                result = find_augmenting_path(
                    residual, v, target, path_so_far + [current], visited
                )
            v += 1
    return result


def bottleneck(residual, path):
    """Return the smallest capacity among the edges along path.

    path is a list of vertices, for example [0, 1, 5, 6, 7], so its edges are
    (0,1), (1,5), (5,6), (6,7). Use the 'assume the first is smallest, then
    revise' scan from COMP 170. Do not use min().
    """
    weakest = residual[path[0]][path[1]]
    for i in range(1, len(path) - 1):
        capacity = residual[path[i]][path[i + 1]]
        if capacity < weakest:
            weakest = capacity
    return weakest


def saturate(residual, path, flow):
    """Send flow along path, changing residual in place.

    For every edge (u, v) on the path: residual[u][v] goes DOWN by flow and the
    back edge residual[v][u] goes UP by flow. An edge whose capacity reaches 0
    is, by convention, no edge, so there is nothing more to do to 'remove' it.
    Returns nothing.
    """
    for i in range(len(path) - 1):
        u = path[i]
        v = path[i + 1]
        residual[u][v] -= flow
        residual[v][u] += flow


def reachable(residual, source):
    """Return the set of vertices reachable from source in residual.

    Follow only edges with capacity > 0. Any traversal will do; the 11/4
    class suggests depth-first. A set (not a list) means each vertex counts
    once.
    """
    seen = {source}
    stack = [source]
    while stack:
        u = stack.pop()
        for v in range(len(residual)):
            if residual[u][v] > 0 and v not in seen:
                seen.add(v)
                stack.append(v)
    return seen


def cut_edges(graph, reachable_set):
    """Return the list of edges (u, v) of the ORIGINAL graph that cross the cut.

    S is reachable_set; T is every other vertex. An edge crosses the cut when
    u is in S, v is not, and graph[u][v] > 0. For every u in S, consider every
    v in T (the 11/6 class). Edges from T back into S are not part of the cut.
    """
    crossing = []
    for u in range(len(graph)):
        if u in reachable_set:
            for v in range(len(graph)):
                if v not in reachable_set and graph[u][v] > 0:
                    crossing.append((u, v))
    return crossing


def ford_fulkerson(graph, source, target):
    """Return (max_flow, cut) for graph.

    max_flow is the sum of the bottlenecks of the augmenting paths you
    saturate. cut is the list of edges (u, v) of the minimum cut, from
    cut_edges. graph itself must come back unchanged: all the work happens on
    a deep copy.

    Raise ValueError if the graph is not acyclic (Part B gives you is_acyclic
    for exactly this).
    """
    if not is_acyclic(graph):
        raise ValueError("ford_fulkerson needs an acyclic graph")
    residual = deep_copy(graph)
    max_flow = 0
    path = find_augmenting_path(residual, source, target, [])
    while path is not None:
        flow = bottleneck(residual, path)
        saturate(residual, path, flow)
        max_flow += flow
        path = find_augmenting_path(residual, source, target, [])
    cut = cut_edges(graph, reachable(residual, source))
    return (max_flow, cut)


# --------------------------- Part B ----------------------------------


def is_acyclic(graph):
    """Return True if the directed graph has no cycle, False if it has one.

    A reciprocal pair (u -> v and v -> u) is a cycle, and so is 0 -> 2 -> 4 ->
    1 -> 0. You cannot see long cycles by eye in a graph of 500 vertices.
    One way, from 10/30: Kahn's algorithm. Copy the graph; repeatedly remove a
    vertex whose in-degree is 0 (column sum of the matrix); if you remove every
    vertex, there was no cycle; if you get stuck with vertices left over, each
    with an incoming edge, there is one. Any correct method is welcome.
    """
    n = len(graph)
    in_degree = [0] * n
    for u in range(n):
        for v in range(n):
            if graph[u][v] > 0:
                in_degree[v] += 1
    ready = []
    for v in range(n):
        if in_degree[v] == 0:
            ready.append(v)
    removed = 0
    while ready:
        u = ready.pop()
        removed += 1
        for v in range(n):
            if graph[u][v] > 0:
                in_degree[v] -= 1
                if in_degree[v] == 0:
                    ready.append(v)
    acyclic = removed == n
    return acyclic


def test_is_acyclic() -> None:
    """YOUR TESTS for Part B.

    Write asserts that check is_acyclic on graphs you build yourself:
      * at least two acyclic graphs (one with more than one source or sink),
      * a graph whose only cycle is a reciprocal pair,
      * a graph whose cycle is longer than two vertices,
      * a graph with a cycle that does not pass through the source.
    Explain in a comment, for each, what it would catch.
    """
    # The two class graphs are DAGs. Catches an is_acyclic that is too eager,
    # e.g. one that calls any vertex with two incoming edges (C, E in
    # CLASS_GRAPH) a cycle, or that counts capacities instead of edges.
    assert is_acyclic(CLASS_GRAPH), "CLASS_GRAPH is acyclic"
    assert is_acyclic(DIAMOND), "DIAMOND is acyclic"

    # Two sources (0, 1) and two sinks (3, 4). Catches code that assumes a
    # single vertex of in-degree 0 and stops after it, or that only searches
    # from vertex 0 and never visits vertex 1.
    two_sources_two_sinks = [
        [0, 0, 7, 0, 0],  # 0 -> 2
        [0, 0, 1, 0, 0],  # 1 -> 2
        [0, 0, 0, 2, 9],  # 2 -> 3, 2 -> 4
        [0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0],
    ]
    assert is_acyclic(two_sources_two_sinks), "two sources, two sinks, no cycle"

    # Empty graph and a single vertex. Catches off-by-one in the "removed
    # every vertex" count and crashes on degenerate input.
    assert is_acyclic([]), "no vertices, no cycle"
    assert is_acyclic([[0]]), "one vertex without a self-loop has no cycle"

    # Only cycle is the reciprocal pair 1 <-> 2, the shape back edges make
    # in a residual graph. Catches a check that looks only for a back edge
    # into the source, or that ignores cycles of length 2.
    reciprocal = [
        [0, 4, 0, 0],  # 0 -> 1
        [0, 0, 3, 0],  # 1 -> 2
        [0, 3, 0, 5],  # 2 -> 1, 2 -> 3
        [0, 0, 0, 0],
    ]
    assert not is_acyclic(reciprocal), "1 <-> 2 is a cycle"

    # The cycle 0 -> 2 -> 4 -> 1 -> 0 from the handout, plus 1 -> 3 so the
    # graph is not just the cycle. Catches a check that only tries pairs
    # (graph[u][v] and graph[v][u]) and misses longer cycles.
    long_cycle = [
        [0, 0, 1, 0, 0],  # 0 -> 2
        [1, 0, 0, 1, 0],  # 1 -> 0, 1 -> 3
        [0, 0, 0, 0, 1],  # 2 -> 4
        [0, 0, 0, 0, 0],
        [0, 1, 0, 0, 0],  # 4 -> 1
    ]
    assert not is_acyclic(long_cycle), "0 -> 2 -> 4 -> 1 -> 0 is a cycle"

    # Source 0 has in-degree 0 and is not on the cycle 2 -> 3 -> 4 -> 2.
    # Catches a DFS that only starts at vertex 0 and stops once 0 is done,
    # or one that only reports cycles that return to the start vertex.
    cycle_off_source = [
        [0, 1, 0, 0, 0, 0],  # 0 -> 1
        [0, 0, 1, 0, 0, 0],  # 1 -> 2
        [0, 0, 0, 1, 0, 0],  # 2 -> 3
        [0, 0, 0, 0, 1, 1],  # 3 -> 4, 3 -> 5
        [0, 0, 1, 0, 0, 0],  # 4 -> 2
        [0, 0, 0, 0, 0, 0],
    ]
    assert not is_acyclic(cycle_off_source), "2 -> 3 -> 4 -> 2 is a cycle"

    # A cycle in a part of the graph the source cannot reach at all.
    # Catches checking only the vertices reachable from vertex 0.
    unreachable_cycle = [
        [0, 1, 0, 0],  # 0 -> 1
        [0, 0, 0, 0],
        [0, 0, 0, 1],  # 2 -> 3
        [0, 0, 1, 0],  # 3 -> 2
    ]
    assert not is_acyclic(unreachable_cycle), "2 <-> 3 is a cycle, even unreachable"

    # A self-loop is a cycle of length 1. Catches loops that skip the
    # diagonal (for v in range(n) if v != u).
    self_loop = [[0, 1], [0, 1]]  # 1 -> 1
    assert not is_acyclic(self_loop), "1 -> 1 is a cycle"

    before = deep_copy(long_cycle)
    is_acyclic(long_cycle)
    assert long_cycle == before, "is_acyclic changed its input"


# =====================================================================
# GIVEN TESTS FOR PART A -- DO NOT CHANGE ANYTHING BELOW THIS LINE
# =====================================================================
# assert condition, "message" does nothing when the condition is True, and
# stops with an AssertionError (and the message) when it is False.
# The runner catches that error so one failing test does not hide the others.
# =====================================================================


def test_deep_copy_is_independent() -> None:
    """Why: destroying an edge of the copy must not destroy the original."""
    original = [[0, 5], [0, 0]]
    copy = deep_copy(original)
    assert copy == original, "the copy must start with the same numbers"
    copy[0][1] = 0  # 'destroy' an edge of the copy
    assert original[0][1] == 5, "changing the copy changed the original"


def test_path_exists_and_is_valid() -> None:
    """Why: an augmenting path starts at S, ends at T, and uses real edges."""
    path = find_augmenting_path(CLASS_GRAPH, 0, 7, [])
    assert path is not None, "there is a path from S to T"
    assert path[0] == 0 and path[-1] == 7, f"path must run S to T, got {path}"
    for i in range(len(path) - 1):
        assert CLASS_GRAPH[path[i]][path[i + 1]] > 0, f"{path} uses a missing edge"


def test_no_path_returns_none() -> None:
    """Why: the loop in ford_fulkerson stops when the path finder says None."""
    cut_off = [[0, 0, 0], [0, 0, 1], [0, 0, 0]]  # no edge out of vertex 0
    assert find_augmenting_path(cut_off, 0, 2, []) is None, "no path should be None"


def test_path_does_not_loop_on_back_edges() -> None:
    """Why: with u -> v and v -> u both present, a careless search never ends."""
    both_ways = [[0, 4, 0], [4, 0, 4], [0, 0, 0]]  # 0 <-> 1, and 1 -> 2
    path = find_augmenting_path(both_ways, 0, 2, [])
    assert path == [0, 1, 2], f"expected [0, 1, 2], got {path}"


def test_bottleneck() -> None:
    """Why: the flow on a path is the capacity of its weakest edge."""
    path = [0, 1, 5, 6, 7]  # S -> A -> E -> F -> T: 40, 5, 5, 15
    assert bottleneck(CLASS_GRAPH, path) == 5, "the weakest edge on this path is 5"
    assert bottleneck(CLASS_GRAPH, [0, 4]) == 40, "a one-edge path is its own bottleneck"


def test_saturate() -> None:
    """Why: forward edges lose capacity, back edges gain the same amount."""
    residual = deep_copy(CLASS_GRAPH)
    saturate(residual, [0, 1, 2, 3, 7], 5)  # S -> A -> B -> C -> T
    assert residual[0][1] == 35, "S -> A: 40 - 5"
    assert residual[1][0] == 5, "A -> S back edge: 0 + 5"
    assert residual[1][2] == 0, "A -> B was saturated"
    assert residual[3][7] == 10, "C -> T: 15 - 5"
    assert CLASS_GRAPH[0][1] == 40, "saturate must change the residual graph only"


def test_reachable() -> None:
    """Why: the cut is found from the vertices the source can still reach."""
    chain = [[0, 1, 0], [0, 0, 0], [0, 0, 0]]  # 0 -> 1 only
    assert reachable(chain, 0) == {0, 1}, "0 reaches itself and 1, not 2"


def test_class_graph_max_flow_and_cut() -> None:
    """Why: the example from class: maximum flow 20, three cut edges."""
    flow, cut = ford_fulkerson(CLASS_GRAPH, 0, 7)
    assert flow == 20, f"maximum flow is 20, got {flow}"
    assert sorted(cut) == [(1, 2), (1, 5), (4, 5)], f"wrong cut: {sorted(cut)}"
    assert sum(CLASS_GRAPH[u][v] for u, v in cut) == flow, (
        "the cut's capacities must add up to the maximum flow"
    )


def test_diamond() -> None:
    """Why: a second graph, small enough to check by hand: 2 + 2 = 4."""
    flow, cut = ford_fulkerson(DIAMOND, 0, 3)
    assert flow == 4, f"maximum flow is 4, got {flow}"
    assert sum(DIAMOND[u][v] for u, v in cut) == 4, "the cut must carry 4"


def test_input_graph_unchanged() -> None:
    """Why: the input is the map; only the working copy may be destroyed."""
    before = deep_copy(CLASS_GRAPH)
    ford_fulkerson(CLASS_GRAPH, 0, 7)
    assert CLASS_GRAPH == before, "ford_fulkerson changed its input graph"


def test_disconnected_target() -> None:
    """Why: no path at all means no flow and no edges to cut."""
    islands = [[0, 1, 0], [0, 0, 0], [0, 0, 0]]  # nothing reaches vertex 2
    flow, cut = ford_fulkerson(islands, 0, 2)
    assert flow == 0 and cut == [], f"expected (0, []), got ({flow}, {cut})"


def test_rejects_a_cycle() -> None:
    """Why: the algorithm is only promised for acyclic graphs (needs Part B)."""
    looped = [[0, 1, 0], [0, 0, 1], [1, 0, 0]]  # 0 -> 1 -> 2 -> 0
    try:
        ford_fulkerson(looped, 0, 2)
        raised = False
    except ValueError:
        raised = True
    assert raised, "a cyclic graph should raise ValueError"


def run_tests() -> None:
    """Run every given test and report the result."""
    tests = [
        test_deep_copy_is_independent,
        test_path_exists_and_is_valid,
        test_no_path_returns_none,
        test_path_does_not_loop_on_back_edges,
        test_bottleneck,
        test_saturate,
        test_reachable,
        test_class_graph_max_flow_and_cut,
        test_diamond,
        test_input_graph_unchanged,
        test_disconnected_target,
        test_rejects_a_cycle,
        test_is_acyclic,  # yours: it passes trivially until you write asserts
    ]
    passed = 0
    for test in tests:
        try:
            test()
            print(f"  ok    {test.__name__}")
            passed += 1
        except Exception as problem:  # a crash is a failure too
            print(f"  FAIL  {test.__name__}: {problem}")
    print(f"\n{passed} of {len(tests)} tests passed.")


if __name__ == "__main__":
    run_tests()
    maximum, edges = ford_fulkerson(CLASS_GRAPH, 0, 7)
    print(f"Maximum flow: {maximum}")
    print("Minimum cut: " + ", ".join(f"{NAMES[u]}->{NAMES[v]}" for u, v in edges))


# =====================================================================
# ANSWERS
# =====================================================================
#
# 1. Ezra's question.
#
#    The search tries neighbors in index order, so on CLASS_GRAPH it finds
#    these four augmenting paths:
#
#        S -> A -> B -> C -> T    bottleneck 5    running total  5
#        S -> A -> E -> C -> T    bottleneck 5    running total 10
#        S -> D -> E -> C -> T    bottleneck 5    running total 15
#        S -> D -> E -> F -> T    bottleneck 5    running total 20
#
#    Saturated edges (residual capacity 0 at the end), 7 of them:
#        A->B (5), A->E (5), B->C (5), C->T (15), D->E (10), E->C (10),
#        E->F (5)
#    Cut edges, S = {S, A, D}, 3 of them:
#        A->B (5), A->E (5), D->E (10)
#
#    Why the bottleneck sum is still right: each path carries its flow from
#    S to T exactly once, and every unit of that flow crosses from the
#    S-side to the T-side somewhere. The four extra saturated edges (B->C,
#    C->T, E->C, E->F) are all on the T-side, downstream of the cut: they
#    are full with the same units that already crossed A->B, A->E or D->E.
#    Summing bottlenecks counts each unit once per path, not once per edge
#    it fills, so filling extra edges adds nothing.
#
#    Why the cut gives the same number: when the loop stops, every edge from
#    S to T is full (otherwise its head would be reachable), and every edge
#    from T back to S carries no flow (otherwise its back edge would make
#    its tail reachable). So the net flow across the cut is exactly the sum
#    of the cut's capacities in the original matrix:
#        CLASS_GRAPH[A][B] + CLASS_GRAPH[A][E] + CLASS_GRAPH[D][E]
#        = 5 + 5 + 10 = 20 = 5 + 5 + 5 + 5.
#    Edges from S to A and S to D carry 40 each in capacity but are inside
#    S; that is why two edges of capacity 40 leave the source yet only 20
#    gets through.
#
# 2. Shallow versus deep.
#
#    In ford_fulkerson, residual = deep_copy(graph) was replaced by
#    residual = graph and the file was run. 9 of 13 pass; these fail:
#
#      test_class_graph_max_flow_and_cut: "wrong cut: []". The flow is still
#        20, but saturate wrote into CLASS_GRAPH itself, so cut_edges looked
#        at the destroyed matrix, where A->B, A->E, D->E are all 0.
#      test_diamond: "the cut must carry 4". Same reason: the test sums
#        capacities from DIAMOND after ford_fulkerson emptied its edges.
#      test_input_graph_unchanged: raises ValueError. The earlier test left
#        back edges in CLASS_GRAPH (A->S next to S->A, ...), so CLASS_GRAPH
#        now has reciprocal pairs and is_acyclic rejects it.
#      test_is_acyclic (mine): its first assert, is_acyclic(CLASS_GRAPH),
#        fails for the same reason.
#    The final ford_fulkerson call under __main__ also crashes with
#    ValueError. residual = graph makes a second name for the same list of
#    rows, so "the working copy" and "the map" are one object; one bad call
#    corrupts every later test that uses the same global graph.
#
#    (Variant: making deep_copy itself return matrix fails 6 tests.
#    test_deep_copy_is_independent fails directly. test_saturate fails on
#    its last assert, and it leaves CLASS_GRAPH corrupted, so
#    test_class_graph_max_flow_and_cut now raises ValueError instead of
#    returning a wrong cut. test_diamond, test_input_graph_unchanged and
#    test_is_acyclic fail as described above.)
#
#    Put back: residual = deep_copy(graph); all 13 pass again.
#
# 3. Is the cut unique?
#
#    No. The chain 0 -> 1 -> 2 with both capacities 1:
#        [[0, 1, 0],
#         [0, 0, 1],
#         [0, 0, 0]]
#    Max flow is 1. {(0, 1)} is a cut of capacity 1 and so is {(1, 2)}.
#    The program returns [(0, 1)], because after saturating, the source
#    reaches only itself; it always reports the minimum cut closest to the
#    source. The capacities of every minimum cut add up to the same number
#    (the max flow), but the edge sets can differ.
#    (DIAMOND, by contrast, has a unique minimum cut {0->2, 1->3}: the other
#    cuts cost 5 or more.)
#
# 4. How long?
#
#    With whole-number capacities every residual capacity stays a whole
#    number, so every bottleneck is at least 1 and each pass of the while
#    loop raises the flow by at least 1. The flow can never exceed F, so the
#    loop runs at most F times (plus one last search that returns None).
#    Each search, with the visited set, expands each vertex at most once and
#    scans one row of n entries, so one pass is O(n^2) and the whole method
#    is O(F * n^2).
#
#    The bound depends on F, not on the size of the graph. With huge
#    capacities a bad choice of paths can push 1 unit at a time. The usual
#    example: 0->1 and 0->2 and 1->3 and 2->3 with capacity M, plus 1->2 with
#    capacity 1. If the search keeps alternating 0->1->2->3 and 0->2->1->3
#    (the second uses the back edge 2->1), each path carries 1 unit and the
#    loop runs 2M times: 2 billion passes for M = 10^9, on a 4-vertex graph.
#    This program's index-order search happens to take 4 passes there
#    (bottlenecks 1, 999999999, 1, 999999999), but nothing in plain
#    Ford-Fulkerson promises that. Choosing the shortest augmenting path
#    (breadth-first search, Edmonds-Karp) bounds the number of passes by a
#    function of n and the number of edges, whatever the capacities.
