<<<<<<< HEAD
import pygame
import time
from config import FPS, AUTO_PLAY_DELAY
import gui
import game_logic
import solver
import threading
# Init Game & Resources
card_images = gui.load_resources()
game_logic.init_board(card_images)

# Trạng thái điều khiển & UI
solver_status = ""
solution_moves = []
auto_play_idx = 0
auto_play_timer = 0

dragging_cards = []
drag_offset_x = drag_offset_y = 0
source_type = source_index = None

def run_solver(algo_name):
    global solver_status, solution_moves, auto_play_idx, auto_play_timer

    init_state = solver.encode_state(game_logic.tableaus, game_logic.free_cells, game_logic.foundations)
    solver_status = f"{algo_name}: đang tính..."
    
    gui.draw_board(game_logic.tableaus, game_logic.free_cells, game_logic.foundations, 
                   dragging_cards, 0, 0, 0, 0, card_images, solver_status, 0, 0)

    t0 = time.time()
    
    # UCS
def run_solver(algo_name):
    global solver_status, solution_moves, auto_play_idx, auto_play_timer

    # 1. Lấy trạng thái hiện tại
    init_state = solver.encode_state(game_logic.tableaus, game_logic.free_cells, game_logic.foundations)
    
    # 2. Xóa lời giải cũ và hiển thị trạng thái chờ
    solution_moves = []
    auto_play_idx = 0
    solver_status = f"{algo_name}: đang tính..."

    # 3. Định nghĩa hàm sẽ chạy trong Thread
    def solver_thread_task(state, name):
        global solver_status, solution_moves, auto_play_idx
        t0 = time.time()
        
        # Gọi A* từ solver.py (đã được bạn cập nhật heuristic và logic A* mới)
        try:
            path = solver.astar_solve(state, W=1.2)
            elapsed = time.time() - t0

            if path is None:
                solver_status = f"{name}: Thất bại ({elapsed:.2f}s)"
                solution_moves = []
            else:
                solver_status = f"{name}: {len(path)} bước | {elapsed:.3f}s"
                solution_moves = path
                auto_play_idx = 0
        except Exception as e:
            solver_status = f"Lỗi: {str(e)}"

    # 4. Tạo và chạy Thread
    thread = threading.Thread(target=solver_thread_task, args=(init_state, algo_name))
    thread.daemon = True  # Thread tự tắt nếu tắt game
    thread.start()

running = True
while running:
    dt = gui.clock.tick(FPS)
    mouse_x, mouse_y = pygame.mouse.get_pos()

    # Xử lý luồng AI Auto-play
    if solution_moves and auto_play_idx < len(solution_moves):
        auto_play_timer += dt
        if auto_play_timer >= AUTO_PLAY_DELAY:
            auto_play_timer = 0
            game_logic.apply_ai_move(solution_moves[auto_play_idx])
            auto_play_idx += 1
            if auto_play_idx >= len(solution_moves):
                solver_status += "  ✓ Xong!"

    # Lắng nghe sự kiện người dùng
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            btn_clicked = False
            for name, rect in gui.buttons.items():
                if rect.collidepoint(mouse_x, mouse_y):
                    solution_moves = []
                    auto_play_idx = 0
                    run_solver(name)
                    btn_clicked = True
                    break
            if btn_clicked: continue

            # Xử lý click chọn bài trên Tableau
            for col_idx, column in enumerate(game_logic.tableaus):
                clicked_row = -1
                for row_idx in range(len(column) - 1, -1, -1):
                    rect_h = 96 if row_idx == len(column) - 1 else 35
                    if pygame.Rect(50 + col_idx * 130, 200 + row_idx * 35, 72, rect_h).collidepoint(mouse_x, mouse_y):
                        clicked_row = row_idx
                        break
                
                if clicked_row != -1:
                    seq = column[clicked_row:]
                    empty_fc = game_logic.free_cells.count(None)
                    empty_cols = sum(1 for c in game_logic.tableaus if not c)
                    max_pickup = game_logic.get_max_movable_cards(empty_fc, empty_cols, moving_to_empty_col=True)
                    
                    if game_logic.is_valid_sequence(seq) and len(seq) <= max_pickup:
                        dragging_cards = seq
                        del game_logic.tableaus[col_idx][clicked_row:]
                        source_type, source_index = 'tableau', col_idx
                        drag_offset_x = (50 + col_idx * 130) - mouse_x
                        drag_offset_y = (200 + clicked_row * 35) - mouse_y
                    break

            # Xử lý click chọn bài trên Freecell
            if not dragging_cards:
                for i in range(4):
                    if game_logic.free_cells[i] and pygame.Rect(50 + i * 130, 40, 72, 96).collidepoint(mouse_x, mouse_y):
                        dragging_cards = [game_logic.free_cells[i]]
                        game_logic.free_cells[i] = None
                        source_type, source_index = 'freecell', i
                        drag_offset_x = (50 + i * 130) - mouse_x
                        drag_offset_y = 40 - mouse_y
                        break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if dragging_cards:
                moved = False
                def try_drop_to(dest_type, coords_list, size=(72, 96)):
                    for idx, (dx, dy) in enumerate(coords_list):
                        if pygame.Rect(dx, dy, *size).collidepoint(mouse_x, mouse_y):
                            if game_logic.validate_drop(dragging_cards, dest_type, idx):
                                game_logic.execute_move(dragging_cards, dest_type, idx)
                                return True
                    return False

                moved = try_drop_to('foundation', [(570 + i * 130, 40) for i in range(4)])
                if not moved: moved = try_drop_to('freecell', [(50 + i * 130, 40) for i in range(4)])
                if not moved:
                    coords = [(50 + i * 130, 200 + max(0, len(game_logic.tableaus[i]) - 1) * 35) for i in range(8)]
                    moved = try_drop_to('tableau', coords, size=(72, 300))
                
                # Trả bài về chỗ cũ nếu không drop được
                if not moved:
                    game_logic.execute_move(dragging_cards, source_type, source_index)
                dragging_cards = []

    # Yêu cầu file GUI vẽ lại toàn bộ frame
    gui.draw_board(game_logic.tableaus, game_logic.free_cells, game_logic.foundations, 
                   dragging_cards, mouse_x, mouse_y, drag_offset_x, drag_offset_y, 
                   card_images, solver_status, auto_play_idx, len(solution_moves))
=======
import pygame
import time
import os
from config import FPS, AUTO_PLAY_DELAY, MUSIC_PATH, SAVE_PATH
import gui
import game_logic
import solver

# Init Game & Resources
card_images = gui.load_resources()
is_loaded = game_logic.init_game_auto(card_images)

pygame.mixer.init()
try:
    pygame.mixer.music.load(MUSIC_PATH)
    pygame.mixer.music.set_volume(0.2)
    pygame.mixer.music.play(-1)
except pygame.error:
    print("Không tìm thấy file nhạc, game sẽ chạy không nhạc!")

# Trạng thái điều khiển & UI
solver_status = f"Ready (Seed: {game_logic.current_seed})" if not is_loaded else f"Auto-loaded! (Seed: {game_logic.current_seed})"
solution_moves = []
auto_play_idx = 0
auto_play_timer = 0

dragging_cards = []
drag_offset_x = drag_offset_y = 0
source_type = source_index = None

def run_solver(algo_name):
    global solver_status, solution_moves, auto_play_idx, auto_play_timer

    init_state = solver.encode_state(game_logic.tableaus, game_logic.free_cells, game_logic.foundations)
    solver_status = f"{algo_name}: Đang tính..."

    gui.draw_board(game_logic.tableaus, game_logic.free_cells, game_logic.foundations,
                   dragging_cards, 0, 0, 0, 0, card_images, solver_status, 0, 0, False)

    algo_map = {
        "BFS": solver.bfs_solve,
        "DFS": solver.dfs_solve,
        "UCS": solver.ucs_solve,
        "A*": solver.astar_solve,
    }

    t0 = time.time()
    tabs, fcs, founds = game_logic.get_current_state()
    result = solver.run_solver(algo_name, tabs, fcs, founds)
    elapsed = time.time() - t0

    path = result

    if path is None:
        solver_status = f"{algo_name}: Không tìm ra <lời giải ({elapsed:.2f}s)"
        solution_moves = []
    else:
        if isinstance(path[0], int):
            path = [path]
        solver_status = f"{algo_name}: {len(path)} bước  |  {elapsed:.3f}s"
        solution_moves = path
        auto_play_idx = 0
        auto_play_timer = 0


running = True
while running:
    dt = gui.clock.tick(FPS)
    mouse_x, mouse_y = pygame.mouse.get_pos()
    is_won = game_logic.check_win()

    if is_won:
        if os.path.exists(SAVE_PATH):
            try:
                os.remove(SAVE_PATH)
            except OSError:
                pass

    # Xử lý luồng AI Auto-play
    if solution_moves and auto_play_idx < len(solution_moves) and not is_won:
        auto_play_timer += dt
        if auto_play_timer >= AUTO_PLAY_DELAY:
            auto_play_timer = 0
            game_logic.apply_ai_move(solution_moves[auto_play_idx])
            auto_play_idx += 1
            if auto_play_idx >= len(solution_moves):
                solver_status += "  • Xong!"
                solution_moves = []
                auto_play_idx = 0

    # Lắng nghe sự kiện người dùng
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not solution_moves:
            btn_clicked = False
            for name, rect in gui.buttons.items():
                if rect.collidepoint(mouse_x, mouse_y):
                    if name in ["BFS", "DFS", "UCS", "A*"] and not is_won:
                        solution_moves = []
                        auto_play_idx = 0
                        run_solver(name)
                    elif name == "Undo":
                        if game_logic.history:
                            game_logic.restore_state(game_logic.history.pop())
                            solver_status = f"Undo! ({len(game_logic.history)} left)"
                    elif name == "Save":
                        if not is_won:
                            game_logic.save_game()
                            solver_status = "Game Saved!"
                    elif name == "Restart":
                        game_logic.init_board(card_images, seed=game_logic.current_seed)
                        solution_moves = []
                        solver_status = "Game Restarted!"
                    elif name == "New Game":
                        game_logic.init_board(card_images)
                        solution_moves = []
                        solver_status = f"New Game (Seed: {game_logic.current_seed})"

                    btn_clicked = True
                    break

            if btn_clicked: continue

            # Xử lý click chọn bài trên Tableau
            if not is_won:
                for col_idx, column in enumerate(game_logic.tableaus):
                    clicked_row = -1
                    for row_idx in range(len(column) - 1, -1, -1):
                        rect_h = 96 if row_idx == len(column) - 1 else 35
                        if pygame.Rect(50 + col_idx * 130, 200 + row_idx * 35, 72, rect_h).collidepoint(mouse_x,
                                                                                                        mouse_y):
                            clicked_row = row_idx
                            break

                    if clicked_row != -1:
                        seq = column[clicked_row:]
                        empty_fc = game_logic.free_cells.count(None)
                        empty_cols = sum(1 for c in game_logic.tableaus if not c)
                        max_pickup = game_logic.get_max_movable_cards(empty_fc, empty_cols, moving_to_empty_col=True)

                        if game_logic.is_valid_sequence(seq) and len(seq) <= max_pickup:
                            # Lưu lịch sử trước khi di chuyển
                            game_logic.history.append(game_logic.get_current_state())

                            dragging_cards = seq
                            del game_logic.tableaus[col_idx][clicked_row:]
                            source_type, source_index = 'tableau', col_idx
                            drag_offset_x = (50 + col_idx * 130) - mouse_x
                            drag_offset_y = (200 + clicked_row * 35) - mouse_y
                        break

                # Xử lý click chọn bài trên Freecell
                if not dragging_cards:
                    for i in range(4):
                        if game_logic.free_cells[i] and pygame.Rect(50 + i * 130, 40, 72, 96).collidepoint(mouse_x,
                                                                                                           mouse_y):
                            # Lưu lịch sử trước khi di chuyển
                            game_logic.history.append(game_logic.get_current_state())

                            dragging_cards = [game_logic.free_cells[i]]
                            game_logic.free_cells[i] = None
                            source_type, source_index = 'freecell', i
                            drag_offset_x = (50 + i * 130) - mouse_x
                            drag_offset_y = 40 - mouse_y
                            break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and not solution_moves:
            if dragging_cards:
                moved = False


                def try_drop_to(dest_type, coords_list, size=(72, 96)):
                    for idx, (dx, dy) in enumerate(coords_list):
                        if pygame.Rect(dx, dy, *size).collidepoint(mouse_x, mouse_y):
                            if game_logic.validate_drop(dragging_cards, dest_type, idx):
                                game_logic.execute_move(dragging_cards, dest_type, idx)
                                return True
                    return False


                moved = try_drop_to('foundation', [(570 + i * 130, 40) for i in range(4)])
                if not moved: moved = try_drop_to('freecell', [(50 + i * 130, 40) for i in range(4)])
                if not moved:
                    coords = [(50 + i * 130, 200 + max(0, len(game_logic.tableaus[i]) - 1) * 35) for i in range(8)]
                    moved = try_drop_to('tableau', coords, size=(72, 300))

                # Trả bài về chỗ cũ nếu drop không hợp lệ
                if not moved:
                    game_logic.execute_move(dragging_cards, source_type, source_index)
                    if game_logic.history:
                        game_logic.history.pop()  # Xóa state rác vì di chuyển hỏng

                dragging_cards = []

    # Yêu cầu file GUI vẽ lại toàn bộ frame
    gui.draw_board(game_logic.tableaus, game_logic.free_cells, game_logic.foundations,
                   dragging_cards, mouse_x, mouse_y, drag_offset_x, drag_offset_y,
                   card_images, solver_status, auto_play_idx, len(solution_moves), is_won)
>>>>>>> origin/final
pygame.quit()