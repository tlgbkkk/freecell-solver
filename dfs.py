import time
import gc
import psutil
import os

FOUNDATION_SUITS = ['s', 'h', 'd', 'c']
SUIT_TO_INDEX = {s: i for i, s in enumerate(FOUNDATION_SUITS)}

def get_current_memory_usage():
    try:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)  # Chuyển sang MB
    except:
        return 0

def get_color(suit):
    return 'red' if suit in ['d', 'h'] else 'black'

def encode_state(tableaus, free_cells, foundations):
    """Canonical encoding using sorted tuples for maximum speed."""
    fcs = tuple(sorted(c for c in free_cells if c is not None))
    tabs = tuple(sorted(tuple(col) for col in tableaus)) 
    return (tuple(foundations), fcs, tabs)

def is_safe_to_foundation(card, foundations):
    rank, suit = card
    suit_idx = SUIT_TO_INDEX[suit]
    if foundations[suit_idx] != rank - 1:
        return False
    if rank <= 2: return True
    color = get_color(suit)
    opp_suits = ['s', 'c'] if color == 'red' else ['d', 'h']
    for opp_suit in opp_suits:
        if foundations[SUIT_TO_INDEX[opp_suit]] < rank - 1: 
            return False
    return True

def generate_child_states(state):
    tableaus, free_cells, foundations = state
    
    # 1. Ưu tiên tuyệt đối: Safe Foundation moves (Cắt tỉa ngay lập tức)
    for col_idx, col in enumerate(tableaus):
        if col and is_safe_to_foundation(col[-1], foundations):
            card = col[-1]
            new_tabs = list(tableaus)
            new_tabs[col_idx] = col[:-1]
            new_founds = list(foundations)
            new_founds[SUIT_TO_INDEX[card[1]]] += 1
            return [(tuple(new_tabs), free_cells, tuple(new_founds))]

    for fc_idx, card in enumerate(free_cells):
        if card and is_safe_to_foundation(card, foundations):
            new_fcs = list(free_cells)
            new_fcs[fc_idx] = None
            new_founds = list(foundations)
            new_founds[SUIT_TO_INDEX[card[1]]] += 1
            return [(tableaus, tuple(new_fcs), tuple(new_founds))]

    children_with_priority = []
    empty_fc = free_cells.count(None)
    empty_cols = sum(1 for col in tableaus if not col)
    max_movable = (1 + empty_fc) * (1 << empty_cols)

    # 2. Tableau to Tableau
    for col_idx, col in enumerate(tableaus):
        if not col: continue
        for seq_idx in range(len(col) - 1, -1, -1):
            seq = col[seq_idx:]
            if len(seq) > 1:
                c1, c2 = col[seq_idx], col[seq_idx+1]
                if get_color(c1[1]) == get_color(c2[1]) or c1[0] != c2[0] + 1:
                    break
            
            if len(seq) > max_movable: continue

            for t_idx, t_col in enumerate(tableaus):
                if t_idx == col_idx: continue
                
                priority = 0
                can_move = False
                
                if not t_col:
                    if len(seq) <= (1 + empty_fc) * (1 << (empty_cols - 1 if empty_cols > 0 else 0)):
                        can_move = True
                        priority = 10 
                elif get_color(t_col[-1][1]) != get_color(seq[0][1]) and seq[0][0] == t_col[-1][0] - 1:
                    can_move = True
                    priority = 5 + len(seq)

                if can_move:
                    new_tabs = list(tableaus)
                    new_tabs[col_idx] = col[:seq_idx]
                    new_tabs[t_idx] = t_col + seq
                    children_with_priority.append((priority, (tuple(new_tabs), free_cells, foundations)))

    # 3. Freecell to Tableau
    for f_idx, card in enumerate(free_cells):
        if card is None: continue
        for t_idx, t_col in enumerate(tableaus):
            if not t_col or (get_color(t_col[-1][1]) != get_color(card[1]) and card[0] == t_col[-1][0] - 1):
                new_tabs = list(tableaus)
                new_tabs[t_idx] = t_col + (card,)
                new_fcs = list(free_cells)
                new_fcs[f_idx] = None
                children_with_priority.append((8, (tuple(new_tabs), tuple(new_fcs), foundations)))

    # 4. Tableau to Freecell
    if empty_fc > 0:
        for col_idx, col in enumerate(tableaus):
            if not col: continue
            new_tabs = list(tableaus)
            new_tabs[col_idx] = col[:-1]
            for f_idx, slot in enumerate(free_cells):
                if slot is None:
                    new_fcs = list(free_cells)
                    new_fcs[f_idx] = col[-1]
                    children_with_priority.append((1, (tuple(new_tabs), tuple(new_fcs), foundations)))
                    break

    children_with_priority.sort(key=lambda x: x[0], reverse=True)
    return [child[1] for child in children_with_priority]

def run_dfs(start_tabs, start_fcs, start_founds, solver_ctx):
    start_time = time.time()
    initial_memory = get_current_memory_usage()
    peak_memory = initial_memory
    
    solver_ctx.update({
        'expanded': 0, 
        'queue_size': 0, 
        'elapsed_time': 0, 
        'is_solving': True,
        'current_algo': 'DFS',
        'initial_memory': initial_memory,
        'peak_memory': peak_memory,
        'current_memory': initial_memory,
        'status': "Running DFS..."
    })
    
    start_state = (tuple(start_tabs), tuple(start_fcs), tuple(start_founds))
    start_enc = encode_state(*start_state)
    
    # DFS sử dụng Stack thuần (List trong Python)
    stack = [(start_state, start_enc)]
    visited = {start_enc}
    parent_map = {start_enc: (None, start_state)}
    
    while stack:
        # Nếu UI đã bị tắt, ngắt luồng ngay lập tức
        if not solver_ctx.get('is_solving'):
            break

        # Cập nhật thông tin và nhường CPU (Tránh treo UI)
        if solver_ctx['expanded'] % 100 == 0:
            current_mem = get_current_memory_usage()
            solver_ctx['current_memory'] = current_mem
            if current_mem > peak_memory:
                peak_memory = current_mem
                solver_ctx['peak_memory'] = peak_memory
            
            solver_ctx['queue_size'] = len(stack)
            solver_ctx['elapsed_time'] = time.time() - start_time
            
            if current_mem > 10240:
                solver_ctx['status'] = f"Memory limit reached ({current_mem:.1f}MB)"
                solver_ctx['is_solving'] = False
                solver_ctx['path'] = []
                return
            
            if current_mem > 500:
                gc.collect()
            
            # Hàm này nhường Python GIL, giúp UI nhận được sự kiện chuột/cập nhật frame liên tục
            time.sleep(0.001)

        curr_state, curr_enc = stack.pop()
        solver_ctx['expanded'] += 1

        # Check điều kiện thắng
        if sum(curr_state[2]) == 52:
            path = []
            curr = curr_enc
            while curr is not None:
                p_enc, state = parent_map[curr]
                path.append(state)
                curr = p_enc
            solver_ctx['path'] = path[::-1]
            final_mem = get_current_memory_usage()
            solver_ctx['peak_memory'] = max(solver_ctx.get('peak_memory', final_mem), final_mem)
            solver_ctx['status'] = "Solved!"
            solver_ctx['is_solving'] = False
            return
        
        children = generate_child_states(curr_state)
        
        # Với Stack (LIFO), phần tử đưa vào cuối cùng sẽ được lấy ra đầu tiên.
        # generate_child_states trả về list từ ưu tiên cao -> thấp.
        # Ta cần đảo ngược list để trạng thái tốt nhất được append sau cùng và DFS sẽ duyệt nó ngay.
        children.reverse() 

        for child in children:
            child_enc = encode_state(*child)
            if child_enc not in visited:
                visited.add(child_enc)
                parent_map[child_enc] = (curr_enc, child)
                stack.append((child, child_enc))
    
    if solver_ctx.get('is_solving'): # Nếu duyệt hết không thấy kết quả
        solver_ctx['is_solving'] = False
        solver_ctx['status'] = "No Solution Found"
    gc.collect()

def run_bfs(start_tabs, start_fcs, start_founds, solver_ctx):
    """ Hàm Dummy giúp file freecell.py không bị lỗi ImportError khi import run_bfs """
    solver_ctx['status'] = "BFS disabled. Please click DFS."
    solver_ctx['is_solving'] = False