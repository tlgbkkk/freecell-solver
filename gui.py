import pygame
import os
from config import WIDTH, HEIGHT, BG_COLOR, PICS_DIR

pygame.init()
pygame.font.init()
font = pygame.font.SysFont('Arial', 20, bold=True)
font_small = pygame.font.SysFont('Arial', 14)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("FreeCell Solver")
clock = pygame.time.Clock()

<<<<<<< HEAD
buttons = {
    "BFS": pygame.Rect(50,  720, 100, 40),
    "DFS": pygame.Rect(170, 720, 100, 40),
    "UCS": pygame.Rect(290, 720, 100, 40),
    "A*":  pygame.Rect(410, 720, 100, 40),
=======
# Bổ sung các nút còn thiếu
buttons = {
    "BFS": pygame.Rect(50, 720, 80, 40),
    "DFS": pygame.Rect(140, 720, 80, 40),
    "UCS": pygame.Rect(230, 720, 80, 40),
    "A*": pygame.Rect(320, 720, 80, 40),
    "Undo": pygame.Rect(410, 720, 80, 40),
    "Save": pygame.Rect(500, 720, 80, 40),
    "Restart": pygame.Rect(810, 720, 120, 40),
    "New Game": pygame.Rect(950, 720, 120, 40)
>>>>>>> origin/final
}

def load_resources():
    card_images = {}
    required_images = ["bottom0.gif", "bottom1.gif", "bottom2.gif", "bottom3.gif", "shade.gif"]
    for s in ['c', 'd', 'h', 's']:
        for r in range(1, 14):
            required_images.append(f"{r:02d}{s}.gif")

    for img_name in required_images:
        path = os.path.join(PICS_DIR, img_name)
        if os.path.exists(path):
            card_images[img_name] = pygame.image.load(path).convert_alpha()
        else:
            placeholder = pygame.Surface((72, 96))
            placeholder.fill((200, 0, 0))
            card_images[img_name] = placeholder
    return card_images

<<<<<<< HEAD
def draw_board(tableaus, free_cells, foundations, dragging_cards, mouse_x, mouse_y, drag_offset_x, drag_offset_y, card_images, solver_status, auto_play_idx, total_moves):
=======
def draw_board(tableaus, free_cells, foundations, dragging_cards, mouse_x, mouse_y, drag_offset_x, drag_offset_y, card_images, solver_status, auto_play_idx, total_moves, is_won=False):
>>>>>>> origin/final
    screen.fill(BG_COLOR)

    # Free cells
    for i in range(4):
        screen.blit(card_images["shade.gif"], (50 + i * 130, 40))
<<<<<<< HEAD
        if free_cells[i]: screen.blit(free_cells[i]['img'], (50 + i * 130, 40))
=======
        if free_cells[i] and free_cells[i] not in dragging_cards:
            screen.blit(free_cells[i]['img'], (50 + i * 130, 40))
>>>>>>> origin/final

    # Foundations
    for i in range(4):
        screen.blit(card_images[f"bottom{i}.gif"], (570 + i * 130, 40))
<<<<<<< HEAD
        if foundations[i]: screen.blit(foundations[i][-1]['img'], (570 + i * 130, 40))
=======
        if foundations[i]:
            screen.blit(foundations[i][-1]['img'], (570 + i * 130, 40))
>>>>>>> origin/final

    # Tableau
    for col_idx, col_cards in enumerate(tableaus):
        for row_idx, card_info in enumerate(col_cards):
            screen.blit(card_info['img'], (50 + col_idx * 130, 200 + row_idx * 35))

    # Dragging cards
    if dragging_cards:
        for i, card_info in enumerate(dragging_cards):
            screen.blit(card_info['img'], (mouse_x + drag_offset_x, mouse_y + drag_offset_y + i * 35))

<<<<<<< HEAD
    # Buttons
    for name, rect in buttons.items():
        hover = rect.collidepoint(mouse_x, mouse_y)
        bg    = (160, 200, 255) if hover else (210, 228, 255)
        pygame.draw.rect(screen, bg, rect, border_radius=6)
        pygame.draw.rect(screen, (60, 100, 180), rect, 2, border_radius=6)
        ts = font.render(name, True, (20, 20, 80))
        screen.blit(ts, ts.get_rect(center=rect.center))

=======
>>>>>>> origin/final
    # Status bar background
    pygame.draw.rect(screen, (10, 60, 10), pygame.Rect(40, 766, WIDTH - 80, 26), border_radius=4)
    if solver_status:
        st = font_small.render(solver_status, True, (200, 255, 160))
        screen.blit(st, (50, 771))

    # Progress bar
    if total_moves > 0:
        done  = min(auto_play_idx, total_moves)
        bw = int((WIDTH - 80) * done / total_moves)
        pygame.draw.rect(screen, (0, 220, 80), pygame.Rect(40, 762, bw, 4))

<<<<<<< HEAD
=======
    if is_won:
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(150)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))

        win_font_big = pygame.font.SysFont('Arial', 120, bold=True)
        win_text = win_font_big.render("You Win!", True, (0, 255, 0))
        shadow_text = win_font_big.render("You Win!", True, (0, 50, 0))
        text_rect = win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))

        screen.blit(shadow_text, (text_rect.x + 5, text_rect.y + 5))
        screen.blit(win_text, text_rect)

    for name, rect in buttons.items():
        hover = rect.collidepoint(mouse_x, mouse_y)
        if is_won and name in ["New Game", "Restart"]:
            bg = (255, 200, 0) if hover else (255, 255, 255)
        else:
            bg = (160, 200, 255) if hover else (210, 228, 255)

        pygame.draw.rect(screen, bg, rect, border_radius=6)
        pygame.draw.rect(screen, (60, 100, 180), rect, 2, border_radius=6)
        ts = font.render(name, True, (0, 0, 0))
        screen.blit(ts, ts.get_rect(center=rect.center))

>>>>>>> origin/final
    pygame.display.flip()