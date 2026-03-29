from logic import get_color

def find_cycles(tabs):
    cycles = []
    for col in tabs:
        for xi, x in enumerate(col):
            for yi in range(xi + 1, len(col)):
                y = col[yi]

                if x[1] == y[1] and y[0] < x[0]:
                    cycles.append({'edges': col[xi:yi + 1]})
    return cycles

def min_edges_to_break(cycles):
    if not cycles: return 0
    edge_map = {}

    for i, cyc in enumerate(cycles):
        for edge in cyc['edges']:
            if edge not in edge_map: edge_map[edge] = []
            edge_map[edge].append(i)
    
    alive_cycles = set(range(len(cycles)))
    removed_count = 0
    sorted_edges = sorted(edge_map.keys(), key = lambda e: len(edge_map[e]), reverse=True)

    for egde in sorted_edges:
        if not alive_cycles: break
        hits = [c_idx for c_idx in edge_map[edge] if c_idx in alive_cycles]
        if hits:
            for h in hits: alive_cycles.remove(h)
            removed_count += 1
    
    return removed_count

def compute_heuristics(state):
    tabs, fcs, founds = state
    mf = sum(founds)
    cycles = find_cycles(tabs)
    me = min_edges_to_break(cycles)

    return (52 - mf) + me