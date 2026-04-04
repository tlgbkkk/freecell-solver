<<<<<<< HEAD
"""
FreeCell Solver — solver.py
============================
Bốn thuật toán độc lập: BFS, DFS, UCS, A*

Chi phí UCS (điều chỉnh trong MOVE_COSTS bên dưới):
  0 — lên móng              : miễn phí, bắt buộc
  1 — tab→tab ≥2 bài        : xây chuỗi dài, tốt nhất
  2 — tab→tab 1 bài / fc→tab: di chuyển bình thường
  3 — vào cột trống         : tốn tài nguyên quý
  4 — tab→freecell          : đắt nhất, chặn tương lai

UCS dùng Dijkstra (heapq) + parent_map — không lưu path trong heap.
BFS / DFS / A* KHÔNG bị ảnh hưởng.
"""

import heapq
from collections import deque
from config import MAX_NODES, SUIT_ORDER

# ================================================================
#  BẢNG CHI PHÍ UCS  — chỉnh tại đây để thay đổi hành vi UCS
# ================================================================
#  Ý nghĩa từng khóa:
#   'foundation'   : đặt bài lên móng (tab→found hoặc fc→found)
#   'build_multi'  : tab→tab dời ≥2 bài vào cột CÓ bài (xây chuỗi dài)
#   'normal'       : tab→tab 1 bài vào cột có bài, hoặc fc→tab vào cột có bài
#   'to_empty_col' : bất kỳ nước nào đích là cột TRỐNG
#   'to_freecell'  : tab→freecell (đắt nhất — lãng phí ô chờ)
MOVE_COSTS = {
    'foundation'   : 0,
    'build_multi'  : 1,
    'normal'       : 2,
    'to_empty_col' : 3,
    'to_freecell'  : 4,
}

# ================================================================
#  MÃ HÓA TRẠNG THÁI  — dùng chung
# ================================================================
def card_to_int(card_dict):
    s = SUIT_ORDER.index(card_dict['suit'])
    return s * 13 + (card_dict['rank'] - 1)
=======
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

>>>>>>> origin/final

def encode_state(tabs, fcs, founds):
    t = tuple(tuple(card_to_int(c) for c in col) for col in tabs)
    f = tuple(card_to_int(c) if c else -1 for c in fcs)
<<<<<<< HEAD
    d = tuple(len(col) for col in founds)
    return (t, f, d)

def is_goal(state):
    return all(d == 13 for d in state[2])

def canonicalize(state):
    """Chuẩn hóa chung (BFS/DFS/A*): sort tableau + freecell."""
    t, f, d = state
    return (tuple(sorted(t)), tuple(sorted(f)), d)

# ================================================================
#  TIỆN ÍCH
# ================================================================
def _suit(n):  return n // 13
def _rank(n):  return n % 13 + 1
def _black(n): return _suit(n) in (0, 3)

def _max_move(fcs, tabs, to_empty=False):
    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)
    if to_empty and ec > 0:
        ec -= 1
    return (1 + ef) * (2 ** ec)

=======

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


>>>>>>> origin/final
def is_safe_to_foundation(card_int, founds):
    r = _rank(card_int)
    if r <= 2: return True
    s = _suit(card_int)
    if s == 0 or s == 3:
        return founds[1] >= r - 1 and founds[2] >= r - 1
    else:
        return founds[0] >= r - 1 and founds[3] >= r - 1

<<<<<<< HEAD
def _apply(tabs, fcs, founds, move):
    tabs   = [list(c) for c in tabs]
    fcs    = list(fcs)
=======

def _apply(tabs, fcs, founds, move):
    tabs = [list(c) for c in tabs];
    fcs = list(fcs);
>>>>>>> origin/final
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
<<<<<<< HEAD
        moved = tabs[sc][-n:]; tabs[sc] = tabs[sc][:-n]; tabs[dc].extend(moved)
    return (tuple(tuple(c) for c in tabs), tuple(fcs), tuple(founds))

# ================================================================
#  SUCCESSOR CHUNG  (BFS / DFS / A*)
# ================================================================
def get_successors(state):
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc); fcs = list(f_enc); founds = list(d_enc)
=======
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
>>>>>>> origin/final
    results = []

    for ci, col in enumerate(tabs):
        if not col: continue
<<<<<<< HEAD
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (0, ci, s); return [(m, _apply(tabs, fcs, founds, m), 1)]

=======
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
            m = (0, ci, s);
            return [(m, _apply(tabs, fcs, founds, m), 1)]
>>>>>>> origin/final
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and is_safe_to_foundation(card, founds):
<<<<<<< HEAD
            m = (1, fi, s); return [(m, _apply(tabs, fcs, founds, m), 1)]

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (0, ci, s); results.append((m, _apply(tabs, fcs, founds, m), 1))

=======
            m = (1, fi, s);
            return [(m, _apply(tabs, fcs, founds, m), 1)]

    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
            m = (0, ci, s);
            results.append((m, _apply(tabs, fcs, founds, m), 1))
>>>>>>> origin/final
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1 and not is_safe_to_foundation(card, founds):
<<<<<<< HEAD
            m = (1, fi, s); results.append((m, _apply(tabs, fcs, founds, m), 1))
=======
            m = (1, fi, s);
            results.append((m, _apply(tabs, fcs, founds, m), 1))
>>>>>>> origin/final

    for ci, col in enumerate(tabs):
        if not col: continue
        for fi, fc in enumerate(fcs):
            if fc == -1:
<<<<<<< HEAD
                m = (2, ci, fi); results.append((m, _apply(tabs, fcs, founds, m), 1)); break
=======
                m = (2, ci, fi);
                results.append((m, _apply(tabs, fcs, founds, m), 1));
                break
>>>>>>> origin/final

    for fi, card in enumerate(fcs):
        if card == -1: continue
        r, bk = _rank(card), _black(card)
        empty_seen = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
<<<<<<< HEAD
                    m = (3, fi, ci); results.append((m, _apply(tabs, fcs, founds, m), 1))
            else:
                if not empty_seen:
                    m = (3, fi, ci); results.append((m, _apply(tabs, fcs, founds, m), 1))
                    empty_seen = True
=======
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), 1))
            elif not empty_seen:
                m = (3, fi, ci);
                results.append((m, _apply(tabs, fcs, founds, m), 1))
                empty_seen = True
>>>>>>> origin/final

    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
<<<<<<< HEAD
            a = src_col[-(seq_len+1)]; b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1: seq_len += 1
            else: break
        for n in range(1, seq_len + 1):
            top = src_col[-n]; r, bk = _rank(top), _black(top)
=======
            a = src_col[-(seq_len + 1)];
            b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1:
                seq_len += 1
            else:
                break
        for n in range(1, seq_len + 1):
            top = src_col[-n];
            r, bk = _rank(top), _black(top)
>>>>>>> origin/final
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
<<<<<<< HEAD
                m = (4, sc, dc, n); results.append((m, _apply(tabs, fcs, founds, m), 1))

    return results


# ================================================================
#  SUCCESSOR RIÊNG CHO UCS  — cost 5 mức theo chiến thuật
# ================================================================
def _ucs_cost(move, to_empty_col, n_cards):
    """
    Trả về chi phí của một nước đi dựa trên loại và ngữ cảnh.

    mt=0,1 → foundation   : cost = 0  (miễn phí)
    mt=4, n≥2, không trống: cost = 1  (xây chuỗi dài — tốt nhất)
    mt=3 hoặc mt=4 n=1    : cost = 2  (di chuyển bình thường)
    to_empty_col = True   : cost = 3  (dùng cột trống — tốn tài nguyên)
    mt=2 (tab→fc)         : cost = 4  (đắt nhất — lãng phí ô chờ)
    """
    mt = move[0]
    if mt in (0, 1):
        return MOVE_COSTS['foundation']
    if mt == 2:
        return MOVE_COSTS['to_freecell']
    if to_empty_col:
        return MOVE_COSTS['to_empty_col']
    if mt == 4 and n_cards >= 2:
        return MOVE_COSTS['build_multi']
    return MOVE_COSTS['normal']

def get_successors_ucs(state, last_move=None):
    """
    Sinh successor dành riêng cho UCS:
    - Mỗi nước đi mang cost khác nhau theo MOVE_COSTS
    - Pruning A: không đảo ngược nước vừa đi
    - Pruning B: không vào FC nếu bài đã có chỗ trên tableau
    - Pruning C: không dời đơn lẻ sang cột trống khi còn FC + cột trống khác
    """
    t_enc, f_enc, d_enc = state
    tabs = list(t_enc); fcs = list(f_enc); founds = list(d_enc)
    results = []

    # ── Pruning A: xác định nước cấm đảo chiều ─────────────────────
=======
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

>>>>>>> origin/final
    no_fc_to_tab_fi = -1
    no_tab_to_fc_ci = -1
    if last_move is not None:
        mt = last_move[0]
<<<<<<< HEAD
        if mt == 2: no_fc_to_tab_fi = last_move[2]
        elif mt == 3: no_tab_to_fc_ci = last_move[2]

    # ── Pruning B: bài nào đã có nơi hợp lệ trên tableau ───────────
    can_place_on_tab = set()
    for ci_src, col_src in enumerate(tabs):
        if not col_src: continue
        card = col_src[-1]; r, bk = _rank(card), _black(card)
=======
        if mt == 2:
            no_fc_to_tab_fi = last_move[2]
        elif mt == 3:
            no_tab_to_fc_ci = last_move[2]

    can_place_on_tab = set()
    for ci_src, col_src in enumerate(tabs):
        if not col_src: continue
        card = col_src[-1];
        r, bk = _rank(card), _black(card)
>>>>>>> origin/final
        for ci_dst, col_dst in enumerate(tabs):
            if ci_dst == ci_src: continue
            if col_dst:
                dt = col_dst[-1]
<<<<<<< HEAD
                if _black(dt) != bk and _rank(dt) == r + 1:
                    can_place_on_tab.add(card)
=======
                if _black(dt) != bk and _rank(dt) == r + 1: can_place_on_tab.add(card)
>>>>>>> origin/final
            else:
                can_place_on_tab.add(card)

    ef = sum(1 for c in fcs if c == -1)
    ec = sum(1 for col in tabs if not col)

<<<<<<< HEAD
    # ── tab → found  (cost = 0) ────────────────────────────────────
    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1]; s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (0, ci, s)
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

    # ── fc → found  (cost = 0) ────────────────────────────────────
=======
    for ci, col in enumerate(tabs):
        if not col: continue
        card = col[-1];
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
            m = (0, ci, s);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))
>>>>>>> origin/final
    for fi, card in enumerate(fcs):
        if card == -1: continue
        s, r = _suit(card), _rank(card)
        if founds[s] == r - 1:
<<<<<<< HEAD
            m = (1, fi, s)
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

    # ── tab → freecell  (cost = 4, pruning A+B) ───────────────────
=======
            m = (1, fi, s);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['foundation']))

>>>>>>> origin/final
    fc_slot = next((fi for fi, fc in enumerate(fcs) if fc == -1), None)
    if fc_slot is not None:
        for ci, col in enumerate(tabs):
            if not col: continue
<<<<<<< HEAD
            if ci == no_tab_to_fc_ci: continue          # pruning A
            card = col[-1]
            if card in can_place_on_tab: continue        # pruning B
            m = (2, ci, fc_slot)
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['to_freecell']))

    # ── fc → tab  (cost = 2 hoặc 3, pruning A) ────────────────────
    for fi, card in enumerate(fcs):
        if card == -1: continue
        if fi == no_fc_to_tab_fi: continue               # pruning A
=======
            if ci == no_tab_to_fc_ci: continue
            card = col[-1]
            if card in can_place_on_tab: continue
            m = (2, ci, fc_slot);
            results.append((m, _apply(tabs, fcs, founds, m), MOVE_COSTS['to_freecell']))

    for fi, card in enumerate(fcs):
        if card == -1: continue
        if fi == no_fc_to_tab_fi: continue
>>>>>>> origin/final
        r, bk = _rank(card), _black(card)
        local_empty = False
        for ci, col in enumerate(tabs):
            if col:
                top = col[-1]
                if _black(top) != bk and _rank(top) == r + 1:
<<<<<<< HEAD
                    m = (3, fi, ci)
                    cost = _ucs_cost(m, to_empty_col=False, n_cards=1)
                    results.append((m, _apply(tabs, fcs, founds, m), cost))
            else:
                if not local_empty:
                    m = (3, fi, ci)
                    cost = _ucs_cost(m, to_empty_col=True, n_cards=1)
                    results.append((m, _apply(tabs, fcs, founds, m), cost))
                    local_empty = True

    # ── tab → tab  (cost = 1/2/3, pruning C) ──────────────────────
=======
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, False, 1)))
            else:
                if not local_empty:
                    m = (3, fi, ci);
                    results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, True, 1)))
                    local_empty = True

>>>>>>> origin/final
    for sc, src_col in enumerate(tabs):
        if not src_col: continue
        seq_len = 1
        while seq_len < len(src_col):
<<<<<<< HEAD
            a = src_col[-(seq_len+1)]; b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1: seq_len += 1
            else: break

        for n in range(1, seq_len + 1):
            top = src_col[-n]; r, bk = _rank(top), _black(top)
=======
            a = src_col[-(seq_len + 1)];
            b = src_col[-seq_len]
            if _black(a) != _black(b) and _rank(a) == _rank(b) + 1:
                seq_len += 1
            else:
                break

        for n in range(1, seq_len + 1):
            top = src_col[-n];
            r, bk = _rank(top), _black(top)
>>>>>>> origin/final
            empty_seen = False
            for dc, dst_col in enumerate(tabs):
                if dc == sc: continue
                to_empty = not dst_col
                if to_empty:
                    if empty_seen: continue
<<<<<<< HEAD
                    # Pruning C: đơn lẻ sang cột trống chỉ khi hết FC
=======
>>>>>>> origin/final
                    if n == 1 and ef > 0 and ec > 1: continue
                    empty_seen = True
                if n > _max_move(fcs, tabs, to_empty=to_empty): continue
                if dst_col:
                    dt = dst_col[-1]
                    if _black(dt) == bk or _rank(dt) != r + 1: continue
<<<<<<< HEAD
                m = (4, sc, dc, n)
                cost = _ucs_cost(m, to_empty_col=to_empty, n_cards=n)
                results.append((m, _apply(tabs, fcs, founds, m), cost))
=======
                m = (4, sc, dc, n);
                results.append((m, _apply(tabs, fcs, founds, m), _astar_cost(m, to_empty, n)))
>>>>>>> origin/final

    return results


<<<<<<< HEAD

# ================================================================
#  CHUẨN HÓA RIÊNG CHO UCS
# ================================================================
def canonicalize_ucs(state):
    """
    Mạnh hơn canonicalize thông thường:
    - Sort tableau (empty cols đều như nhau, cols cùng nội dung đều như nhau)
    - Sort freecell (thứ tự ô không quan trọng)
    Nhận dạng nhiều trạng thái tương đương hơn → giảm branching factor.
    """
    t, f, d = state
    sorted_t = tuple(sorted(t, key=lambda col: (len(col) == 0, col)))
    sorted_f = tuple(sorted(f))
    return (sorted_t, sorted_f, d)


# ================================================================
#  UCS — Dijkstra với cost 5 mức, parent_map, không lưu path trong heap
# ================================================================
def ucs_solve(init):
    """
    Uniform Cost Search với bảng chi phí MOVE_COSTS 5 mức.

    Vì cost không còn là {0,1} mà là {0,1,2,3,4}, không thể dùng
    0-1 BFS nữa — cần Dijkstra thực sự với heapq.

    Vẫn giữ tất cả optimization từ phiên bản trước:
      • parent_map  : không lưu path trong heap (tiết kiệm bộ nhớ ×30)
      • closed set  : không expand lại state đã xử lý
      • canonicalize_ucs : nhận dạng trạng thái tương đương mạnh hơn
      • get_successors_ucs: pruning A/B/C riêng biệt
      • last_move   : truyền qua raw_move dict để pruning đảo chiều

    heap: (g, counter, state_can)
    raw_of[state_can]   = raw state  (để generate successors)
    last_of[state_can]  = last move  (để pruning A)
    parent_map[state_can] = (parent_can, move)
    """
    if is_goal(init): return []

    init_can = canonicalize_ucs(init)
    cnt = 0
    heap = [(0, cnt, init_can)]

    dist       = {init_can: 0}
    closed     = set()
    parent_map = {init_can: None}
    raw_of     = {init_can: init}
    last_of    = {init_can: None}   # last_move dẫn đến state này

    nodes_expanded = 0

    while heap:
        g, _, state_can = heapq.heappop(heap)

        if state_can in closed:
            continue
        if g > dist.get(state_can, float('inf')):
            continue

        state = raw_of[state_can]

        if is_goal(state):
            path = []
            cur = state_can
            while parent_map[cur] is not None:
                par_can, move = parent_map[cur]
                path.append(move)
                cur = par_can
            path.reverse()
            return path

        closed.add(state_can)
        nodes_expanded += 1
        if nodes_expanded > MAX_NODES:
            return None

        last_move = last_of[state_can]

        for move, ns, c in get_successors_ucs(state, last_move):
            ns_can = canonicalize_ucs(ns)
            if ns_can in closed:
                continue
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
#  BFS  (không thay đổi)
# ================================================================
def bfs_solve(init):
    if is_goal(init): return []
    q = deque([(init, [])])
    seen = {canonicalize(init)}
    n = 0
    while q:
        state, path = q.popleft()
        n += 1
        if n > MAX_NODES: return None
        for move, ns, _ in get_successors(state):
            ns_can = canonicalize(ns)
            if ns_can in seen: continue
            np = path + [move]
            if is_goal(ns): return np
            seen.add(ns_can)
            q.append((ns, np))
    return None


# ================================================================
#  DFS  (không thay đổi)
# ================================================================
def dfs_solve(init):
    if is_goal(init): return []
    stack = [(init, [])]
    seen = {canonicalize(init)}
    n = 0
    while stack:
        state, path = stack.pop()
        n += 1
        if n > MAX_NODES: return None
        for move, ns, _ in get_successors(state):
            ns_can = canonicalize(ns)
            if ns_can in seen: continue
            np = path + [move]
            if is_goal(ns): return np
            seen.add(ns_can)
            stack.append((ns, np))
    return None


# ================================================================
#  A*  (không thay đổi)
# ================================================================

def find_cycles(tabs):
    """
    Tìm các chu kỳ (cycles) trong tableau. 
    Trong solver.py, lá bài là số nguyên, ta dùng _suit(x) và _rank(x) để giải mã.
    """
=======
# ================================================================
#  HÀM HEURISTIC THÔNG MINH CHO A*
# ================================================================

def find_cycles(tabs):
>>>>>>> origin/final
    cycles = []
    for col in tabs:
        for xi, x in enumerate(col):
            for yi in range(xi + 1, len(col)):
                y = col[yi]
<<<<<<< HEAD
                # Nếu cùng chất và lá nằm dưới (y) có rank nhỏ hơn lá nằm trên (x)
=======
>>>>>>> origin/final
                if _suit(x) == _suit(y) and _rank(y) < _rank(x):
                    cycles.append({'edges': col[xi:yi + 1]})
    return cycles

<<<<<<< HEAD
def min_edges_to_break(cycles):
    """Tính số cạnh tối thiểu cần phá vỡ để giải quyết các chu kỳ."""
    if not cycles: return 0
    edge_map = {}

    for i, cyc in enumerate(cycles):
        for edge in cyc['edges']:
            if edge not in edge_map: 
                edge_map[edge] = []
            edge_map[edge].append(i)
    
=======

def min_edges_to_break(cycles):
    if not cycles: return 0
    edge_map = {}
    for i, cyc in enumerate(cycles):
        for edge in cyc['edges']:
            if edge not in edge_map: edge_map[edge] = []
            edge_map[edge].append(i)

>>>>>>> origin/final
    alive_cycles = set(range(len(cycles)))
    removed_count = 0
    sorted_edges = sorted(edge_map.keys(), key=lambda e: len(edge_map[e]), reverse=True)

    for edge in sorted_edges:
        if not alive_cycles: break
        hits = [c_idx for c_idx in edge_map[edge] if c_idx in alive_cycles]
        if hits:
<<<<<<< HEAD
            for h in hits: 
                alive_cycles.remove(h)
            removed_count += 1
    
    return removed_count

def heuristic(state):
    """
    Hàm Heuristic = (52 - số bài trên móng) + số bước tối thiểu bẻ gãy cycle.
    """
    tabs, _, founds = state
    mf = sum(founds)
    cycles = find_cycles(tabs)
    me = min_edges_to_break(cycles)

    return (52 - mf) + me

def astar_solve(init, W=1.2):

    if is_goal(init): return []
    
    init_can = canonicalize(init)
    cnt = 0
    
    h_start = heuristic(init)
    # heap lưu trữ: (f_score, g_score, counter, state_can)
    heap = [(W * h_start, 0, cnt, init_can)]
    
    dist = {init_can: 0}
    closed = set()
    
    # Sử dụng parent_map và raw_of để traceback (tối ưu bộ nhớ giống astar.py)
    parent_map = {init_can: None}
    raw_of = {init_can: init}
    
    nodes_expanded = 0
    
    while heap:
        f, g, _, state_can = heapq.heappop(heap)
        
        # Bỏ qua nếu đã xét hoặc tìm thấy đường đi ngắn hơn trước đó
        if state_can in closed:
            continue
        if g > dist.get(state_can, float('inf')):
            continue
            
        state = raw_of[state_can]
        
        # Kiểm tra trạng thái đích
        if is_goal(state):
            path = []
            cur = state_can
            while parent_map[cur] is not None:
                par_can, move = parent_map[cur]
                path.append(move)
                cur = par_can
            path.reverse()
            return path
            
        closed.add(state_can)
        nodes_expanded += 1
        
        # Giới hạn số lượng nodes (chống treo máy)
        #if nodes_expanded > MAX_NODES:
        #    return None
            

        for move, ns, c in get_successors_ucs(state): 
            ns_can = canonicalize(ns)
            if ns_can in closed:
                continue
                
            ng = g + c 
=======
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
>>>>>>> origin/final
            if ng < dist.get(ns_can, float('inf')):
                dist[ns_can] = ng
                parent_map[ns_can] = (state_can, move)
                raw_of[ns_can] = ns
<<<<<<< HEAD
=======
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
>>>>>>> origin/final
                cnt += 1

                f_score = ng + (W * heuristic(ns))
                heapq.heappush(heap, (f_score, ng, cnt, ns_can))
<<<<<<< HEAD
    return None
=======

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
>>>>>>> origin/final
