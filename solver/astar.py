import heapq
import time
import tracemalloc # Thư viện để đo RAM
from logic import encode_state, get_successors, decode_state
from solver.heuristics import compute_heuristics

def run_astar_search(start_tabs, start_fcs, start_founds, solver_ctx, W=1.2):
    # 1. Bắt đầu đo RAM và thời gian
    tracemalloc.start()
    start_time = time.time()
    
    start_state = (tuple(start_tabs), tuple(start_fcs), tuple(start_founds))
    start_encoded = encode_state(*start_state)

    h_start = compute_heuristics(start_state)
    open_set = [(W * h_start, 0, start_encoded)]

    came_from = {start_encoded: None}
    g_score = {start_encoded: 0}

    explored = 0
    solver_ctx['is_solving'] = True
    solver_ctx['status'] = "Solving with A* search..."

    while open_set:
        if not solver_ctx['is_solving']: 
            tracemalloc.stop()
            return

        f, g, curr_encoded = heapq.heappop(open_set)
        explored += 1

        curr_state = decode_state(curr_encoded)

        # Kiểm tra điều kiện thắng
        if sum(curr_state[2]) == 52:
            # 2. Tính toán các thông số sau khi giải xong
            end_time = time.time()
            current_ram, peak_ram = tracemalloc.get_traced_memory()
            tracemalloc.stop() # Dừng đo RAM
            
            duration = end_time - start_time
            
            path = []
            curr = curr_encoded
            while curr is not None:
                path.append(curr)
                curr = came_from[curr]
            
            # 3. Trả kết quả về giao diện
            path_len = len(path) - 1
            solver_ctx['path'] = path[::-1]
            
            # Format chuỗi kết quả
            res_msg = (
                f"A* Finished!\n"
                f"- Time: {duration:.2f}s\n"
                f"- Explored: {explored} nodes\n"
                f"- Path Length: {path_len} moves\n"
                f"- Peak RAM: {peak_ram / 1024 / 1024:.2f} MB"
            )
            print(res_msg) # In ra console
            solver_ctx['status'] = f"Solved in {duration:.2f}s | RAM: {peak_ram/1024/1024:.1f}MB"
            solver_ctx['is_solving'] = False
            return
        
        for neighbor in get_successors(*curr_state):
            neighbor_encoded = encode_state(*neighbor)
            tentative_g = g + 1

            if neighbor_encoded not in g_score or tentative_g < g_score[neighbor_encoded]:
                came_from[neighbor_encoded] = curr_encoded
                g_score[neighbor_encoded] = tentative_g
                f_score = tentative_g + (W * compute_heuristics(neighbor))
                heapq.heappush(open_set, (f_score, tentative_g, neighbor_encoded))

        if explored % 500 == 0:
            solver_ctx['status'] = f"A* explored: {explored}..."

    tracemalloc.stop()
    solver_ctx['status'] = "A* failed to find solution."
    solver_ctx['is_solving'] = False
 