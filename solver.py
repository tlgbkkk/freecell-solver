"""
FreeCell Solver — solver.py
============================
Bốn thuật toán: BFS, DFS, UCS, A*

Nguồn gốc:
  BFS  — parent_map thay lưu path trong queue (từ bfs.py)
  DFS  — priority ordering cho children (từ dfs.py)
  UCS  — Dijkstra 5 mức cost + pruning A/B/C
  A*   — Weighted W=1.2 + heuristic cycle detection (từ heuristics.py + astar.py)

Tất cả dùng chung: int encoding, canonicalize, _apply, is_goal.
"""

import heapq
from collections import deque
from config import MAX_NODES, SUIT_ORDER

# ================================================================
#  HẰNG SỐ ĐIỀU CHỈNH
# ================================================================

# UCS: bảng chi phí — chỉnh ở đây để thay đổi hành vi
MOVE_COSTS = {
    'foundation'   : 0,   # lên móng      — miễn phí
    'build_multi'  : 1,   # tab→tab ≥2 bài vào cột có bài
    'normal'       : 2,   # di chuyển bình thường
    'to_empty_col' : 3,   # đích là cột trống
    'to_freecell'  : 4,   # tab→FC — đắt nhất
}

# A*: W > 1 cho phép lời giải dài hơn tối ưu tối đa W lần,
# đổi lại tốc độ tìm kiếm nhanh hơn đáng kể
ASTAR_WEIGHT = 1.2


# ================================================================
#  MÃ HÓA TRẠNG THÁI  — dùng chung cho mọi thuật toán
# ================================================================

def card_to_int(card_dict):
    """Dict bài → số nguyên 0–51.  suit*13 + (rank-1)."""
    s = SUIT_ORDER.index(card_dict['suit'])
    return s * 13 + (card_dict['rank'] - 1)

def encode_state(tabs, fcs, founds):
    """Snapshot bàn chơi thành tuple hashable."""
    t = tuple(tuple(card_to_int(c) for c in col) for col in tabs)
    f = tuple(card_to_int(c) if c else -1 for c in fcs)
    d = tuple(len(col) for col in founds)
    return (t, f, d)

def is_goal(state):
    return all(d == 13 for d in state[2])

def canonicalize(state):
    """Chuẩn hóa BFS/DFS/A*: sort tableau + freecell."""
    t, f, d = state
    return (tuple(sorted(t)), tuple(sorted(f)), d)

def canonicalize_ucs(state):
    """Chuẩn hóa mạnh hơn cho UCS: phân biệt cột trống vs có bài."""
    t, f, d = state
    sorted_t = tuple(sorted(t, key=lambda col: (len(col) == 0, col)))
    sorted_f = tuple(sorted(f))
    return (sorted_t, sorted_f, d)


# ================================================================
#  HÀM TIỆN ÍCH
# ================================================================

def _suit(n):  return n // 13
def _rank(n):  return n % 13 + 1
def _black(n): return _suit(n) in (0, 3)   # s=0, c=3 đen; h=1, d=2 đỏ

def _max_move(fcs, tabs, to_empty=False):
    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)
    if to_empty and ec > 0:
        ec -= 1
    return (1 + ef) * (2 ** ec)

def is_safe_to_foundation(card_int, founds):
    """Bài có thể lên móng vĩnh viễn mà không cần dùng làm bước đệm."""
    r = _rank(card_int)
    if r <= 2: return True
    s = _suit(card_int)
    if s == 0 or s == 3:
        return founds[1] >= r - 1 and founds[2] >= r - 1
    else:
        return founds[0] >= r - 1 and founds[3] >= r - 1

def _apply(tabs, fcs, founds, move):
    """Tạo bản sao state và áp dụng một nước đi."""
    tabs   = [list(c) for c in tabs]
    fcs    = list(fcs)
    founds = list(founds)
    mt = move[0]
    if mt == 0:
        _, ci, si = move;     founds[si] += 1; tabs[ci].pop()
    elif mt == 1:
        _, fi, si = move;     founds[si] += 1; fcs[fi] = -1
    elif mt == 2:
        _, ci, fi = move;     fcs[fi] = tabs[ci][-1]; tabs[ci].pop()
    elif mt == 3:
        _, fi, ci = move;     tabs[ci].append(fcs[fi]); fcs[fi] = -1
    elif mt == 4:
        _, sc, dc, n = move
        moved = tabs[sc][-n:]; tabs[sc] = tabs[sc][:-n]; tabs[dc].extend(moved)
    return (tuple(tuple(c) for c in tabs), tuple(fcs), tuple(founds))

def _reconstruct(parent_map, goal_can):
    """Đi ngược parent_map để lấy danh sách nước đi."""
    path = []
    cur = goal_can
    while parent_map[cur] is not None:
        par_can, move = parent_map[cur]
        path.append(move)
        cur = par_can
    path.reverse()
    return path


# ================================================================
#  SUCCESSOR CHUNG  — BFS và A*
# ================================================================

def get_successors(state):
    """
    Sinh mọi nước đi hợp lệ theo thứ tự:
    1. Safe automove → trả ngay (bắt buộc)
    2. Lên móng không safe
    3. Tab → freecell
    4. FC → tab
    5. Tab → tab (chuỗi)
    """
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc); fcs = list(f_enc); founds = list(d_enc)
    results = []

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (0, ci, s); return [(m, _apply(tabs, fcs, founds, m), 1)]
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (1, fi, s); return [(m, _apply(tabs, fcs, founds, m), 1)]

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (0, ci, s); results.append((m, _apply(tabs, fcs, founds, m), 1))
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (1, fi, s); results.append((m, _apply(tabs, fcs, founds, m), 1))

    for ci, col in enumerate(tabs):
        if not col: continue
        for fi, fc in enumerate(fcs):
            if fc == -1:
                m = (2, ci, fi); results.append((m, _apply(tabs, fcs, founds, m), 1)); break

    for fi, card in enumerate(fcs):
        if card == -1: continue
        r, bk = _rank(card), _black(card)
        empty_seen = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
                    m = (3, fi, ci); results.append((m, _apply(tabs, fcs, founds, m), 1))
            elif not empty_seen:
                m = (3, fi, ci); results.append((m, _apply(tabs, fcs, founds, m), 1))
                empty_seen = True

    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
            a = src_col[-(seq_len+1)]; b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1: seq_len += 1
            else: break
        for n in range(1, seq_len + 1):
            top = src_col[-n]; r, bk = _rank(top), _black(top)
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
                m = (4, sc, dc, n); results.append((m, _apply(tabs, fcs, founds, m), 1))

    return results


# ================================================================
#  SUCCESSOR CHO DFS  — priority ordering từ dfs.py
# ================================================================

def get_successors_dfs(state):
    """
    Sinh successor với điểm ưu tiên (từ dfs.py):
      10 — tab → cột trống   (giải phóng tài nguyên quý)
       8 — fc  → tab         (hạ bài đang chặn FC)
     5+n — tab → tab (n bài) (xây chuỗi; dài hơn = tốt hơn)
       6 — lên móng không safe
       1 — tab → freecell    (tốn ô chờ)

    Trả về list sắp từ THẤP → CAO priority.
    DFS pop từ cuối stack → phần tử ưu tiên cao nhất được duyệt trước.
    """
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc); fcs = list(f_enc); founds = list(d_enc)

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (0, ci, s); return [(m, _apply(tabs, fcs, founds, m), 1)]
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (1, fi, s); return [(m, _apply(tabs, fcs, founds, m), 1)]

    ef  = sum(1 for c in fcs if c == -1)
    ec  = sum(1 for col in tabs if not col)
    scored = []   # [(priority, move, next_state)]

    # Tab → tab
    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
            a = src_col[-(seq_len+1)]; b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1: seq_len += 1
            else: break

        for n in range(1, seq_len + 1):
            top = src_col[-n]; r, bk = _rank(top), _black(top)
            empty_seen = False
            for dc, dst_col in enumerate(tabs):
                if dc == sc: continue
                to_empty = not dst_col
                if to_empty:
                    if empty_seen: continue
                    empty_seen = True
                    max_to_empty = (1 + ef) * (2 ** max(0, ec - 1))
                    if n > max_to_empty: continue
                    m = (4, sc, dc, n)
                    scored.append((10, m, _apply(tabs, fcs, founds, m)))
                else:
                    dt = dst_col[-1]
                    if _black(dt) == bk or _rank(dt) != r + 1: continue
                    if n > _max_move(fcs, tabs, to_empty=False): continue
                    m = (4, sc, dc, n)
                    scored.append((5 + n, m, _apply(tabs, fcs, founds, m)))

    # FC → tab: priority 8
    for fi, card in enumerate(fcs):
        if card == -1: continue
        r, bk = _rank(card), _black(card)
        empty_seen = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
                    m = (3, fi, ci)
                    scored.append((8, m, _apply(tabs, fcs, founds, m)))
            elif not empty_seen:
                m = (3, fi, ci)
                scored.append((8, m, _apply(tabs, fcs, founds, m)))
                empty_seen = True

    # Lên móng không safe: priority 6
    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (0, ci, s)
            scored.append((6, m, _apply(tabs, fcs, founds, m)))
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (1, fi, s)
            scored.append((6, m, _apply(tabs, fcs, founds, m)))

    # Tab → freecell: priority 1
    if ef > 0:
        fc_slot = next(fi for fi, fc in enumerate(fcs) if fc == -1)
        for ci, col in enumerate(tabs):
            if not col: continue
            m = (2, ci, fc_slot)
            scored.append((1, m, _apply(tabs, fcs, founds, m)))

    scored.sort(key=lambda x: x[0])
    return [(m, ns, 1) for _, m, ns in scored]


# ================================================================
#  SUCCESSOR CHO UCS  — cost 5 mức + pruning A/B/C
# ================================================================

def _ucs_cost(move, to_empty_col, n_cards):
    mt = move[0]
    if mt in (0, 1):             return MOVE_COSTS['foundation']
    if mt == 2:                  return MOVE_COSTS['to_freecell']
    if to_empty_col:             return MOVE_COSTS['to_empty_col']
    if mt == 4 and n_cards >= 2: return MOVE_COSTS['build_multi']
    return MOVE_COSTS['normal']

def get_successors_ucs(state, last_move=None):
    """
    Successor riêng cho UCS:
    - Mỗi nước mang cost từ MOVE_COSTS
    - Pruning A: không đảo ngược nước vừa đi
    - Pruning B: không vào FC nếu bài đã có chỗ trên tableau
    - Pruning C: không dời đơn lẻ sang cột trống khi còn FC + cột trống khác
    """
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc); fcs = list(f_enc); founds = list(d_enc)
    results = []

    no_fc_to_tab_fi = -1
    no_tab_to_fc_ci = -1
    if last_move is not None:
        mt = last_move[0]
        if mt == 2: no_fc_to_tab_fi = last_move[2]
        elif mt == 3: no_tab_to_fc_ci = last_move[2]

    can_place_on_tab = set()
    for ci_src, col_src in enumerate(tabs):
        if not col_src: continue
        card = col_src[-1]; r, bk = _rank(card), _black(card)
        for ci_dst, col_dst in enumerate(tabs):
            if ci_dst == ci_src: continue
            if col_dst:
                dt = col_dst[-1]
                if _black(dt) != bk and _rank(dt) == r + 1:
                    can_place_on_tab.add(card)
            else:
                can_place_on_tab.add(card)

    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (0, ci, s)
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (1, fi, s)
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

    fc_slot = next((fi for fi, fc in enumerate(fcs) if fc == -1), None)
    if fc_slot is not None:
        for ci, col in enumerate(tabs):
            if not col: continue
            if ci == no_tab_to_fc_ci: continue
            card = col[-1]
            if card in can_place_on_tab: continue
            m = (2, ci, fc_slot)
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
                    m = (3, fi, ci)
                    results.append((m, _apply(tabs, fcs, founds, m), _ucs_cost(m, False, 1)))
            elif not local_empty:
                m = (3, fi, ci)
                results.append((m, _apply(tabs, fcs, founds, m), _ucs_cost(m, True, 1)))
                local_empty = True

    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
            a = src_col[-(seq_len+1)]; b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1: seq_len += 1
            else: break
        for n in range(1, seq_len + 1):
            top = src_col[-n]; r, bk = _rank(top), _black(top)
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
                m = (4, sc, dc, n)
                results.append((m, _apply(tabs, fcs, founds, m), _ucs_cost(m, to_empty, n)))

    return results


# ================================================================
#  HEURISTIC CHO A*  — ported từ heuristics.py (bug fixed)
# ================================================================

def _find_cycles(tabs):
    """
    Phát hiện bài cùng chất bị chôn vùi nhau trong cùng một cột.

    Ví dụ: cột [7♠, K♣, 3♠] — 7♠ ở sâu hơn, 3♠ ở trên, cùng chất ♠,
    rank(3♠) < rank(7♠) → 3♠ chặn 7♠ lên móng → cần ít nhất 1 nước đi thêm.

    (Ported từ heuristics.py sang int encoding)
    """
    cycles = []
    for col in tabs:
        for xi in range(len(col)):
            x = col[xi]                          # bài ở sâu (đáy)
            for yi in range(xi + 1, len(col)):
                y = col[yi]                      # bài gần top
                if _suit(x) == _suit(y) and _rank(y) < _rank(x):
                    cycles.append(col[xi:yi + 1])
    return cycles

def _min_breaks(cycles):
    """
    Greedy set cover: số bài tối thiểu cần dỡ để phá vỡ mọi cycle.

    Bug fix so với heuristics.py gốc: biến vòng lặp là 'egde' (typo)
    nhưng body dùng 'edge' → NameError tiềm ẩn. Đã sửa thành 'card'.
    """
    if not cycles: return 0
    edge_map = {}
    for i, cyc in enumerate(cycles):
        for card in cyc:
            if card not in edge_map:
                edge_map[card] = []
            edge_map[card].append(i)

    alive   = set(range(len(cycles)))
    removed = 0
    for card in sorted(edge_map, key=lambda c: len(edge_map[c]), reverse=True):
        if not alive: break
        hits = [i for i in edge_map[card] if i in alive]
        if hits:
            for h in hits: alive.remove(h)
            removed += 1
    return removed

def heuristic(state):
    """
    h(n) = (bài chưa lên móng) + (số cycle cần phá).

    Admissible: mỗi bài cần ≥1 nước đi, mỗi cycle cần ≥1 nước đi thêm.
    Mạnh hơn h = 52 - sum(founds) — tính đến chôn vùi cùng chất.
    (Ported từ heuristics.py + compute_heuristics trong astar.py)
    """
    t_enc, _, d_enc = state
    base    = 52 - sum(d_enc)
    cycles  = _find_cycles(t_enc)
    penalty = _min_breaks(cycles)
    return base + penalty


# ================================================================
#  BFS — parent_map từ bfs.py, không lưu path trong queue
# ================================================================

def bfs_solve(init):
    """
    BFS tìm đường ngắn nhất theo số bước.
    Dùng parent_map thay lưu list path tại mỗi node trong queue.
    Tiết kiệm RAM: O(n) thay O(n × depth).
    """
    if is_goal(init): return []

    init_can   = canonicalize(init)
    q          = deque([init_can])
    seen       = {init_can}
    parent_map = {init_can: None}
    raw_of     = {init_can: init}
    n = 0

    while q:
        state_can = q.popleft()
        state     = raw_of[state_can]
        n += 1
        if n > MAX_NODES: return None

        for move, ns, _ in get_successors(state):
            ns_can = canonicalize(ns)
            if ns_can in seen: continue
            seen.add(ns_can)
            parent_map[ns_can] = (state_can, move)
            raw_of[ns_can]     = ns

            if is_goal(ns):
                return _reconstruct(parent_map, ns_can)

            q.append(ns_can)

    return None


# ================================================================
#  DFS — priority ordering từ dfs.py + parent_map
# ================================================================

def dfs_solve(init):
    """
    DFS với priority ordering children từ dfs.py.
    Ưu tiên: vào cột trống (10) > hạ FC (8) > xây chuỗi (5+n) >
             lên móng không safe (6) > tab→FC (1).
    Dùng parent_map thay lưu path trong stack.
    """
    if is_goal(init): return []

    init_can   = canonicalize(init)
    stack      = [init_can]
    seen       = {init_can}
    parent_map = {init_can: None}
    raw_of     = {init_can: init}
    n = 0

    while stack:
        state_can = stack.pop()
        state     = raw_of[state_can]
        n += 1
        if n > MAX_NODES: return None

        if is_goal(state):
            return _reconstruct(parent_map, state_can)

        # Sorted thấp→cao: stack LIFO → pop cao trước → duyệt đúng thứ tự ưu tiên
        for move, ns, _ in get_successors_dfs(state):
            ns_can = canonicalize(ns)
            if ns_can in seen: continue
            seen.add(ns_can)
            parent_map[ns_can] = (state_can, move)
            raw_of[ns_can]     = ns
            stack.append(ns_can)

    return None


# ================================================================
#  UCS — Dijkstra 5 mức cost + pruning A/B/C + parent_map
# ================================================================

def ucs_solve(init):
    """
    Uniform Cost Search với MOVE_COSTS 5 mức.
    Tìm đường tối ưu theo tổng chi phí (ít nước đi "đắt" nhất).
    heap: (g, counter, state_can) — không lưu path hay raw state trong heap.
    """
    if is_goal(init): return []

    init_can   = canonicalize_ucs(init)
    cnt        = 0
    heap       = [(0, cnt, init_can)]
    dist       = {init_can: 0}
    closed     = set()
    parent_map = {init_can: None}
    raw_of     = {init_can: init}
    last_of    = {init_can: None}
    nodes      = 0

    while heap:
        g, _, state_can = heapq.heappop(heap)

        if state_can in closed: continue
        if g > dist.get(state_can, float('inf')): continue

        state = raw_of[state_can]

        if is_goal(state):
            return _reconstruct(parent_map, state_can)

        closed.add(state_can)
        nodes += 1
        if nodes > MAX_NODES: return None

        for move, ns, c in get_successors_ucs(state, last_of[state_can]):
            ns_can = canonicalize_ucs(ns)
            if ns_can in closed: continue
            ng = g + c
            if ng < dist.get(ns_can, float('inf')):
                dist[ns_can]       = ng
                parent_map[ns_can] = (state_can, move)
                raw_of[ns_can]     = ns
                last_of[ns_can]    = move
                cnt += 1
                heapq.heappush(heap, (ng, cnt, ns_can))

    return None


# ================================================================
#  A* — Weighted W=1.2 + cycle heuristic + parent_map
# ================================================================

def astar_solve(init):
    """
    Weighted A* với W = ASTAR_WEIGHT (mặc định 1.2, từ astar.py).
    f(n) = g(n) + W * h(n)

    W > 1: cho phép lời giải dài hơn tối ưu tối đa W lần,
           đổi lại heap nhỏ hơn và tìm kiếm nhanh hơn nhiều.
    Heuristic cycle detection từ heuristics.py — mạnh hơn h = 52 - sum.
    Dùng parent_map thay lưu path trong heap.
    """
    if is_goal(init): return []

    init_can   = canonicalize(init)
    cnt        = 0
    heap       = [(ASTAR_WEIGHT * heuristic(init), 0, cnt, init_can)]
    dist       = {init_can: 0}
    closed     = set()
    parent_map = {init_can: None}
    raw_of     = {init_can: init}
    n = 0

    while heap:
        _, g, _, state_can = heapq.heappop(heap)

        if state_can in closed: continue
        if g > dist.get(state_can, float('inf')): continue

        state = raw_of[state_can]

        if is_goal(state):
            return _reconstruct(parent_map, state_can)

        closed.add(state_can)
        n += 1
        if n > MAX_NODES: return None

        for move, ns, c in get_successors(state):
            ns_can = canonicalize(ns)
            if ns_can in closed: continue
            ng = g + c
            if ng < dist.get(ns_can, float('inf')):
                dist[ns_can]       = ng
                parent_map[ns_can] = (state_can, move)
                raw_of[ns_can]     = ns
                cnt += 1
                f = ng + ASTAR_WEIGHT * heuristic(ns)
                heapq.heappush(heap, (f, ng, cnt, ns_can))

    return None
