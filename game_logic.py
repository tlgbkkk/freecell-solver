import random
<<<<<<< HEAD
from pysol_cards.deal_game import Game

# Trạng thái toàn cục của bàn chơi
=======
import json
import os
from pysol_cards.deal_game import Game
from config import SAVE_PATH

>>>>>>> origin/final
tableaus = []
free_cells = [None] * 4
foundations = [[] for _ in range(4)]
foundation_suits = ['s', 'h', 'd', 'c']

<<<<<<< HEAD
def init_board(card_images):
    global tableaus, free_cells, foundations
    random_seed = random.randint(1, 100000)
    fc_logic = Game('freecell', random_seed , 'ms')
    fc_logic.deal()
    fc_logic.freecell()

    tableaus = []
    free_cells = [None] * 4
    foundations = [[] for _ in range(4)]

    def get_card_filename(card):
        suits = ['c', 'd', 'h', 's']
        rank = (card.rank % 13)
        if rank == 0: rank = 13
        return f"{rank:02d}{suits[card.suit % 4]}.gif"

    for col in fc_logic.board.columns.cols:
        column_data = []
        for card in col:
            filename = get_card_filename(card)
            if filename in card_images:
                rank = int(filename[:2])
                suit = filename[2]
                column_data.append({
                    'img': card_images[filename],
                    'name': filename,
                    'rank': rank,
                    'suit': suit,
                    'color': 'red' if suit in ['d', 'h'] else 'black'
                })
        tableaus.append(column_data)
=======
history = []
current_seed = 0


def make_card(rank, suit, card_images):
    filename = f"{rank:02d}{suit}.gif"
    return {
        'img': card_images.get(filename),
        'name': filename,
        'rank': rank,
        'suit': suit,
        'color': 'red' if suit in ['d', 'h'] else 'black'
    }


def init_board(card_images, seed=None):
    global tableaus, free_cells, foundations, current_seed, history

    game_num = random.randint(1, 1000000) if seed is None else seed
    current_seed = game_num
    history.clear()

    fc_logic = Game(game_id="freecell", game_num=game_num, which_deals="ms")
    fc_logic.deal()
    fc_logic.freecell()

    tableaus = [[] for _ in range(8)]
    free_cells = [None] * 4
    foundations = [[] for _ in range(4)]

    suit_map = {0: 'c', 1: 'd', 2: 'h', 3: 's'}

    for i, col in enumerate(fc_logic.board.columns.cols):
        for card in col:
            tableaus[i].append(make_card(card.rank, suit_map[card.suit % 4], card_images))


def init_game_auto(card_images):
    global tableaus, free_cells, foundations, current_seed, history

    if os.path.exists(SAVE_PATH):
        try:
            with open(SAVE_PATH, "r") as f:
                data = json.load(f)
            tableaus = [[make_card(c[0], c[1], card_images) for c in col] for col in data['tableaus']]
            free_cells = [make_card(c[0], c[1], card_images) if c else None for c in data['free_cells']]
            foundations = [[make_card(c[0], c[1], card_images) for c in f] for f in data['foundations']]
            current_seed = data.get('seed', 0)
            history.clear()
            return True  # Đã load thành công
        except Exception as e:
            print(f"Lỗi đọc file save: {e}. Đang tạo game mới...")

    init_board(card_images)
    return False


def save_game():
    data = {
        "tableaus": [[(c['rank'], c['suit']) for c in col] for col in tableaus],
        "free_cells": [(c['rank'], c['suit']) if c else None for c in free_cells],
        "foundations": [[(c['rank'], c['suit']) for c in f] for f in foundations],
        "seed": current_seed
    }
    with open(SAVE_PATH, "w") as f:
        json.dump(data, f)


def get_current_state():
    return (
        [list(col) for col in tableaus],
        list(free_cells),
        [list(f) for f in foundations]
    )


def restore_state(state):
    global tableaus, free_cells, foundations
    tableaus, free_cells, foundations = state


def check_win():
    return sum(len(f) for f in foundations) == 52

>>>>>>> origin/final

def get_max_movable_cards(empty_fc, empty_cols, moving_to_empty_col=False):
    if moving_to_empty_col and empty_cols > 0:
        empty_cols -= 1
    return (1 + empty_fc) * (2 ** empty_cols)

<<<<<<< HEAD
def is_valid_sequence(cards):
    for i in range(len(cards) - 1):
        if cards[i]['color'] == cards[i+1]['color'] or cards[i]['rank'] != cards[i+1]['rank'] + 1:
            return False
    return True

=======

def is_valid_sequence(cards):
    for i in range(len(cards) - 1):
        if cards[i]['color'] == cards[i + 1]['color'] or cards[i]['rank'] != cards[i + 1]['rank'] + 1:
            return False
    return True


>>>>>>> origin/final
def validate_drop(cards, dest_type, dest_idx):
    if not cards: return False
    first_card = cards[0]
    if dest_type == 'foundation':
        if len(cards) > 1: return False
        target_suit = foundation_suits[dest_idx]
        top_rank = foundations[dest_idx][-1]['rank'] if foundations[dest_idx] else 0
        return first_card['suit'] == target_suit and first_card['rank'] == top_rank + 1
    elif dest_type == 'freecell':
        if len(cards) > 1: return False
        return free_cells[dest_idx] is None
    elif dest_type == 'tableau':
        col = tableaus[dest_idx]
        empty_fc = free_cells.count(None)
        empty_cols = sum(1 for c in tableaus if not c)
        if not col:
            return len(cards) <= get_max_movable_cards(empty_fc, empty_cols, moving_to_empty_col=True)
        else:
            if len(cards) > get_max_movable_cards(empty_fc, empty_cols, moving_to_empty_col=False):
                return False
            target_card = col[-1]
            return first_card['color'] != target_card['color'] and first_card['rank'] == target_card['rank'] - 1
    return False

<<<<<<< HEAD
=======

>>>>>>> origin/final
def execute_move(cards, dest_type, dest_idx):
    if dest_type == 'foundation':
        foundations[dest_idx].append(cards[0])
    elif dest_type == 'freecell':
        free_cells[dest_idx] = cards[0]
    elif dest_type == 'tableau':
        tableaus[dest_idx].extend(cards)

<<<<<<< HEAD
def apply_ai_move(move):
    mt = move[0]
    if mt == 0:   # tab->found
        _, ci, si = move
        foundations[si].append(tableaus[ci].pop())
    elif mt == 1: # fc->found
        _, fi, si = move
        foundations[si].append(free_cells[fi])
        free_cells[fi] = None
    elif mt == 2: # tab->fc
        _, ci, fi = move
        free_cells[fi] = tableaus[ci].pop()
    elif mt == 3: # fc->tab
        _, fi, ci = move
        tableaus[ci].append(free_cells[fi])
        free_cells[fi] = None
    elif mt == 4: # tab->tab
=======

def apply_ai_move(move):
    mt = move[0]
    if mt == 0:  # tab->found
        _, ci, si = move
        foundations[si].append(tableaus[ci].pop())
    elif mt == 1:  # fc->found
        _, fi, si = move
        foundations[si].append(free_cells[fi])
        free_cells[fi] = None
    elif mt == 2:  # tab->fc
        _, ci, fi = move
        free_cells[fi] = tableaus[ci].pop()
    elif mt == 3:  # fc->tab
        _, fi, ci = move
        tableaus[ci].append(free_cells[fi])
        free_cells[fi] = None
    elif mt == 4:  # tab->tab
>>>>>>> origin/final
        _, sc, dc, n = move
        moved = tableaus[sc][-n:]
        tableaus[sc] = tableaus[sc][:-n]
        tableaus[dc].extend(moved)