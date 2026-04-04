import time
import heapq
import os
import platform
from collections import deque
from config import MAX_NODES, SUIT_ORDER

# Thử import psutil cho Windows
try:
    import psutil

    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# ================================================================
#  HẰNG SỐ ĐIỀU CHỈNH
# ================================================================

MOVE_COSTS = {
    'foundation': 0,
    'build_multi': 1,
    'normal': 2,
    'to_empty_col': 3,
    'to_freecell': 4,
}

ASTAR_WEIGHT = 1.2


# ================================================================
#  ENCODE STATE
# ================================================================

def card_to_int(card_dict):
    if isinstance(card_dict, dict):
        s = SUIT_ORDER.index(card_dict['suit'])
        return s * 13 + (card_dict['rank'] - 1)
    elif isinstance(card_dict, tuple):
        s = SUIT_ORDER.index(card_dict[1])
        return s * 13 + (card_dict[0] - 1)
    return card_dict


def encode_state(tabs, fcs, founds):
    t = tuple(tuple(card_to_int(c) for c in col) for col in tabs)
    f = tuple(card_to_int(c) if c else -1 for c in fcs)

    parsed_founds = []
    for pile in founds:
        if isinstance(pile, int):
            parsed_founds.append(pile)
        elif isinstance(pile, (list, tuple)):
            parsed_founds.append(len(pile))
        else:
            parsed_founds.append(0)

    d = tuple(parsed_founds)
    return (t, f, d)


def is_goal(state):
    return all(d == 13 for d in state[2])


def canonicalize(state):
    t, f, d = state
    return (tuple(sorted(t)), tuple(sorted(f)), d)


def canonicalize_ucs(state):
    t, f, d = state
    sorted_t = tuple(sorted(t, key=lambda col: (len(col) == 0, col)))
    sorted_f = tuple(sorted(f))
    return (sorted_t, sorted_f, d)


# ----- TỐI ƯU RAM CHO BFS -----
def encode_state_to_bytes(state, sort_cols=True):
    tabs, fcs, founds = state
    b_founds = bytes(founds)
    fc_vals = [c if c != -1 else 255 for c in fcs]
    b_fcs = bytes(sorted(fc_vals) if sort_cols else fc_vals)

    if sort_cols:
        tab_b = [bytes(col) for col in tabs if col]
        tab_b.sort()
    else:
        tab_b = [bytes(col) for col in tabs]

    return b_founds + b_fcs + (b'\xff'.join(tab_b) if tab_b else b'')


def decode_state_from_bytes(b_state):
    founds = tuple(b_state[0:4])
    fcs = tuple((val if val != 255 else -1) for val in b_state[4:8])
    tabs = []
    if len(b_state) > 8:
        for b_col in b_state[8:].split(b'\xff'):
            tabs.append(tuple(b_col))
    while len(tabs) < 8:
        tabs.append(())
    return (tuple(tabs), fcs, founds)


# ================================================================
#  HÀM TIỆN ÍCH
# ================================================================

def _suit(n):  return n // 13


def _rank(n):  return n % 13 + 1


def _black(n): return _suit(n) in (0, 3)


def _max_move(fcs, tabs, to_empty=False):
    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)
    if to_empty and ec > 0: ec -= 1
    return (1 + ef) * (2 ** ec)


def is_safe_to_foundation(card_int, founds):
    r = _rank(card_int)
    if r <= 2: return True
    s = _suit(card_int)
    if s == 0 or s == 3:
        return founds[1] >= r - 1 and founds[2] >= r - 1
    else:
        return founds[0] >= r - 1 and founds[3] >= r - 1


def _apply(tabs, fcs, founds, move):
    tabs = [list(c) for c in tabs];
    fcs = list(fcs);
    founds = list(founds)
    mt = move[0]
    if mt == 0:
        _, ci, si = move; founds[si] += 1; tabs[ci].pop()
    elif mt == 1:
        _, fi, si = move; founds[si] += 1; fcs[fi] = -1
    elif mt == 2:
        _, ci, fi = move; fcs[fi] = tabs[ci][-1]; tabs[ci].pop()
    elif mt == 3:
        _, fi, ci = move; tabs[ci].append(fcs[fi]); fcs[fi] = -1
    elif mt == 4:
        _, sc, dc, n = move
        moved = tabs[sc][-n:];
        tabs[sc] = tabs[sc][:-n];
        tabs[dc].extend(moved)
    return (tuple(tuple(c) for c in tabs), tuple(fcs), tuple(founds))


def _reconstruct(parent_map, goal_can):
    path = []
    cur = goal_can
    while parent_map[cur] is not None:
        par_can, move = parent_map[cur]
        path.append(move)
        cur = par_can
    path.reverse()
    return path


# ================================================================
#  SUCCESSORS (CHO BFS, DFS, UCS)
# ================================================================

def get_successors(state):
    """Hàm kế tiếp cơ bản, chi phí luôn là 1."""
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc);
    fcs = list(f_enc);
    founds = list(d_enc)
    results = []

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (0, ci, s);
            return [(m, _apply(tabs, fcs, founds, m), 1)]
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (1, fi, s);
            return [(m, _apply(tabs, fcs, founds, m), 1)]

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (0, ci, s);
            results.append((m, _apply(tabs, fcs, founds, m), 1))
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (1, fi, s);
            results.append((m, _apply(tabs, fcs, founds, m), 1))

    for ci, col in enumerate(tabs):
        if not col: continue
        for fi, fc in enumerate(fcs):
            if fc == -1:
                m = (2, ci, fi);
                results.append((m, _apply(tabs, fcs, founds, m), 1));
                break

    for fi, card in enumerate(fcs):
        if card == -1: continue
        r, bk = _rank(card), _black(card)
        empty_seen = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), 1))
            elif not empty_seen:
                m = (3, fi, ci);
                results.append((m, _apply(tabs, fcs, founds, m), 1))
                empty_seen = True

    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
            a = src_col[-(seq_len + 1)];
            b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1:
                seq_len += 1
            else:
                break
        for n in range(1, seq_len + 1):
            top = src_col[-n];
            r, bk = _rank(top), _black(top)
            empty_seen = False
            for dc, dst_col in enumerate(tabs):
                if dc == sc: continue
                to_empty = not dst_col
                if to_empty:
                    if empty_seen: continue
                    empty_seen = True
                if n > _max_move(fcs, tabs, to_empty=to_empty): continue
                if dst_col:
                    dt = dst_col[-1]
                    if _black(dt) == bk or _rank(dt) != r + 1: continue
                m = (4, sc, dc, n);
                results.append((m, _apply(tabs, fcs, founds, m), 1))
    return results


def get_successors_dfs(state):
    return reversed(get_successors(state))


# ================================================================
#  SUCCESSORS VÀ PRUNING DÀNH RIÊNG CHO A*
# ================================================================

def _astar_cost(move, to_empty_col, n_cards):
    mt = move[0]
    if mt in (0, 1): return MOVE_COSTS['foundation']
    if mt == 2: return MOVE_COSTS['to_freecell']
    if to_empty_col: return MOVE_COSTS['to_empty_col']
    if mt == 4 and n_cards >= 2: return MOVE_COSTS['build_multi']
    return MOVE_COSTS['normal']


def get_successors_advanced(state, last_move=None):
    """Hàm nâng cao có Pruning A, B, C dành độc quyền cho A*."""
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc);
    fcs = list(f_enc);
    founds = list(d_enc)
    results = []

    no_fc_to_tab_fi = -1
    no_tab_to_fc_ci = -1
    if last_move is not None:
        mt = last_move[0]
        if mt == 2:
            no_fc_to_tab_fi = last_move[2]
        elif mt == 3:
            no_tab_to_fc_ci = last_move[2]

    can_place_on_tab = set()
    for ci_src, col_src in enumerate(tabs):
        if not col_src: continue
        card = col_src[-1];
        r, bk = _rank(card), _black(card)
        for ci_dst, col_dst in enumerate(tabs):
            if ci_dst == ci_src: continue
            if col_dst:
                dt = col_dst[-1]
                if _black(dt) != bk and _rank(dt) == r + 1: can_place_on_tab.add(card)
            else:
                can_place_on_tab.add(card)

    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (0, ci, s);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (1, fi, s);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

    fc_slot = next((fi for fi, fc in enumerate(fcs) if fc == -1), None)
    if fc_slot is not None:
        for ci, col in enumerate(tabs):
            if not col: continue
            if ci == no_tab_to_fc_ci: continue
            card = col[-1]
            if card in can_place_on_tab: continue
            m = (2, ci, fc_slot);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['to_freecell']))

    for fi, card in enumerate(fcs):
        if card == -1: continue
        if fi == no_fc_to_tab_fi: continue
        r, bk = _rank(card), _black(card)
        local_empty = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, False, 1)))
            else:
                if not local_empty:
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, True, 1)))
                    local_empty = True

    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
            a = src_col[-(seq_len + 1)];
            b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1:
                seq_len += 1
            else:
                break

        for n in range(1, seq_len + 1):
            top = src_col[-n];
            r, bk = _rank(top), _black(top)
            empty_seen = False
            for dc, dst_col in enumerate(tabs):
                if dc == sc: continue
                to_empty = not dst_col
                if to_empty:
                    if empty_seen: continue
                    if n == 1 and ef > 0 and ec > 1: continue
                    empty_seen = True
                if n > _max_move(fcs, tabs, to_empty=to_empty): continue
                if dst_col:
                    dt = dst_col[-1]
                    if _black(dt) == bk or _rank(dt) != r + 1: continue
                m = (4, sc, dc, n);
                results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, to_empty, n)))

    return results


# ================================================================
#  HÀM HEURISTIC THÔNG MINH CHO A*
# ================================================================

def find_cycles(tabs):
    cycles = []
    for col in tabs:
        for xi, x in enumerate(col):
            for yi in range(xi + 1, len(col)):
                y = col[yi]
                if _suit(x) == _suit(y) and _rank(y) < _rank(x):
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
    sorted_edges = sorted(edge_map.keys(), key=lambda e: len(edge_map[e]), reverse=True)

    for edge in sorted_edges:
        if not alive_cycles: break
        hits = [c_idx for c_idx in edge_map[edge] if c_idx in alive_cycles]
        if hits:
            for h in hits: alive_cycles.remove(h)
            removed_count += 1
    return removed_count


def heuristic(state):
    tabs, _, d_enc = state
    mf = sum(d_enc)
    cycles = find_cycles(tabs)
    me = min_edges_to_break(cycles)
    return (52 - mf) + me


# ================================================================
#  CÁC THUẬT TOÁN TÌM KIẾM
# ================================================================

def bfs_solve(raw_init):
    init_raw_b = encode_state_to_bytes(raw_init, sort_cols=False)
    init_can_b = encode_state_to_bytes(raw_init, sort_cols=True)
    q = deque([(init_raw_b, init_can_b)])
    seen = {init_can_b}
    parent_map = {init_can_b: None}
    n = 0

    while q:
        raw_b, can_b = q.popleft()
        n += 1
        if n % 5000 == 0: print(f"BFS: Đã duyệt {n:,} trạng thái...")
        if n > MAX_NODES: return None, n, len(parent_map)
        state = decode_state_from_bytes(raw_b)
        if is_goal(state): return _reconstruct(parent_map, can_b), n, len(parent_map)

        for move, ns, _ in get_successors(state):
            ns_can_b = encode_state_to_bytes(ns, sort_cols=True)
            if ns_can_b not in seen:
                seen.add(ns_can_b)
                parent_map[ns_can_b] = (can_b, move)
                ns_raw_b = encode_state_to_bytes(ns, sort_cols=False)
                q.append((ns_raw_b, ns_can_b))
    return None, n, len(parent_map)


def dfs_solve(raw_init):
    init_can = canonicalize(raw_init)
    stack = [(raw_init, init_can)]
    seen = {init_can}
    parent_map = {init_can: None}
    n = 0

    while stack:
        state, state_can = stack.pop()
        n += 1
        if n % 5000 == 0: print(f"DFS: Đã duyệt {n:,} trạng thái...")
        if n > MAX_NODES: return None, n, len(parent_map)
        if is_goal(state): return _reconstruct(parent_map, state_can), n, len(parent_map)

        for move, ns, _ in get_successors_dfs(state):
            ns_can = canonicalize(ns)
            if ns_can not in seen:
                seen.add(ns_can)
                parent_map[ns_can] = (state_can, move)
                stack.append((ns, ns_can))
    return None, n, len(parent_map)


def ucs_solve(raw_init):
    """UCS: Dijkstra 5 mức cost + pruning A/B/C."""
    init_can = canonicalize_ucs(raw_init)
    cnt = 0
    heap = [(0, cnt, init_can)]

    dist = {init_can: 0}
    closed = set()
    parent_map = {init_can: None}
    raw_of = {init_can: raw_init}
    last_of = {init_can: None}  # Bổ sung tracking last_move cho Pruning
    n = 0

    while heap:
        g, _, state_can = heapq.heappop(heap)

        if state_can in closed: continue
        if g > dist.get(state_can, float('inf')): continue

        state = raw_of[state_can]
        if is_goal(state):
            return _reconstruct(parent_map, state_can), n, len(parent_map)

        closed.add(state_can)
        n += 1

        if n % 5000 == 0: print(f"UCS: Đã duyệt {n:,} trạng thái...")
        if n > MAX_NODES: return None, n, len(parent_map)

        last_move = last_of[state_can]

        for move, ns, c in get_successors_advanced(state, last_move):
            ns_can = canonicalize_ucs(ns)
            if ns_can in closed: continue

            ng = g + c
            if ng < dist.get(ns_can, float('inf')):
                dist[ns_can] = ng
                parent_map[ns_can] = (state_can, move)
                raw_of[ns_can] = ns
                last_of[ns_can] = move  # Cập nhật last_move cho node con
                cnt += 1
                heapq.heappush(heap, (ng, cnt, ns_can))

    return None, n, len(parent_map)


def astar_solve(raw_init, W=ASTAR_WEIGHT):
    """A* Nâng Cao: Được buff Heuristic và Pruning riêng biệt."""
    init_can = canonicalize(raw_init)
    cnt = 0
    h_start = heuristic(raw_init)

    heap = [(W * h_start, 0, cnt, init_can)]
    dist = {init_can: 0}
    closed = set()

    parent_map = {init_can: None}
    raw_of = {init_can: raw_init}
    last_of = {init_can: None}
    n = 0

    while heap:
        _, g, _, state_can = heapq.heappop(heap)

        if state_can in closed: continue
        if g > dist.get(state_can, float('inf')): continue

        state = raw_of[state_can]

        if is_goal(state):
            return _reconstruct(parent_map, state_can), n, len(parent_map)

        closed.add(state_can)
        n += 1

        if n % 5000 == 0: print(f"A*: Đã duyệt {n:,} trạng thái...")
        if n > MAX_NODES: return None, n, len(parent_map)

        last_move = last_of[state_can]

        # A* dùng hàm nâng cao để Pruning
        for move, ns, c in get_successors_advanced(state, last_move):
            ns_can = canonicalize(ns)
            if ns_can in closed: continue

            ng = g + c
            if ng < dist.get(ns_can, float('inf')):
                dist[ns_can] = ng
                parent_map[ns_can] = (state_can, move)
                raw_of[ns_can] = ns
                last_of[ns_can] = move
                cnt += 1

                f_score = ng + (W * heuristic(ns))
                heapq.heappush(heap, (f_score, ng, cnt, ns_can))

    return None, n, len(parent_map)


# ================================================================
#  HÀM GET PEAK RAM (CROSS-PLATFORM)
# ================================================================

def get_peak_ram_mb():
    """Lấy đỉnh điểm RAM đã sử dụng từ OS (trả về MB)."""
    if os.name == 'nt':
        if HAS_PSUTIL:
            process = psutil.Process(os.getpid())
            return process.memory_info().peak_wset / (1024 * 1024)
        return -1.0  # Báo lỗi nếu thiếu psutil trên Windows
    else:
        try:
            import resource
            usage = resource.getrusage(resource.RUSAGE_SELF)
            peak_ram = usage.ru_maxrss
            if platform.system() == 'Darwin':
                return peak_ram / (1024 * 1024)  # macOS
            else:
                return peak_ram / 1024  # Linux
        except Exception:
            return -1.0


# ================================================================
#  HÀM RUNNER CHÍNH
# ================================================================

def run_solver(algo_name, start_tabs, start_fcs, start_founds):
    start_time = time.time()

    raw_init = encode_state(start_tabs, start_fcs, start_founds)

    print(f"\n[+] Khởi chạy thuật toán: {algo_name}")
    print("-" * 40)

    if algo_name == 'BFS':
        result = bfs_solve(raw_init)
    elif algo_name == 'DFS':
        result = dfs_solve(raw_init)
    elif algo_name == 'UCS':
        result = ucs_solve(raw_init)
    elif algo_name == 'A*':
        result = astar_solve(raw_init)
    else:
        result = (None, 0, 0)

    path, count, _ = result
    elapsed_time = time.time() - start_time

    # Đo peak RAM thực tế ngay khi thuật toán vừa xong
    peak_ram = get_peak_ram_mb()

    print("\n" + "=" * 40)
    if path is not None:
        print(f"[{algo_name}] SOLVING COMPLETED SUCCESSFULLY!")
        print(f"Time elapsed:  {elapsed_time:.3f} seconds")
        print(f"States exp.:   {count:,}")
        print(f"Path length:   {len(path)} moves")
    else:
        print(f"[{algo_name}] NO SOLUTION FOUND OR MEMORY LIMIT REACHED!")
        print(f"States exp.:   {count:,}")

    if peak_ram > 0:
        print(f"Peak RAM (OS): ~{peak_ram:.2f} MB")
    elif os.name == 'nt' and not HAS_PSUTIL:
        print(f"Peak RAM (OS): Vui lòng cài `pip install psutil` để đo trên Windows.")

    print("=" * 40 + "\n")

    return path
