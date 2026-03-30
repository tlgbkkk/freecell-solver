import collections
import time
import tracemalloc
from logic import encode_state, decode_state, get_successors


def run_bfs(start_tabs, start_fcs, start_founds, ctx):
    tracemalloc.start()
    start_time = time.time()

    start_b = encode_state(start_tabs, start_fcs, start_founds)
    queue = collections.deque([start_b])
    parent_map = {start_b: None}
    count = 0

    while queue and ctx['is_solving']:
        current_b = queue.popleft()
        count += 1

        if current_b[0:4] == b'\x0d\x0d\x0d\x0d':
            elapsed_time = time.time() - start_time
            current_ram, peak_ram = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            peak_ram_mb = peak_ram / (1024 * 1024)
            states_expanded = count

            path = []
            curr = current_b
            while curr is not None:
                path.append(curr)
                curr = parent_map[curr]
            path.reverse()

            print("\n" + "=" * 30)
            print("BFS SOLVING COMPLETED!")
            print(f"Time elapsed: {elapsed_time:.3f} seconds")
            print(f"States expanded: {states_expanded:,}")
            print(f"Path length: {len(path) - 1} moves")
            print(f"Peak RAM usage: {peak_ram_mb:.2f} MB")
            print("=" * 30 + "\n")

            ctx['path'] = path[1:]
            ctx['status'] = "Auto-playing..."
            ctx['is_solving'] = False
            return

        current_tabs, current_fcs, current_founds = decode_state(current_b)

        for s_tabs, s_fcs, s_founds in get_successors(current_tabs, current_fcs, current_founds):
            succ_b = encode_state(s_tabs, s_fcs, s_founds)
            if succ_b not in parent_map:
                parent_map[succ_b] = current_b
                queue.append(succ_b)

        if count % 1000 == 0:
            ctx['status'] = f"BFS: {count:,} states..."

    tracemalloc.stop()
    if ctx['is_solving']:
        print(f"\n❌ BFS FAILED! Explored {count:,} states without finding a solution.\n")
        ctx['status'] = "Finished! (No Solution)"
    ctx['is_solving'] = False