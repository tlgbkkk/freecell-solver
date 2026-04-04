import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PICS_DIR = os.path.join(BASE_DIR, "pics")

WIDTH, HEIGHT = 1100, 800
FPS = 60
BG_COLOR = (20, 100, 20)
AUTO_PLAY_DELAY = 600   # ms

<<<<<<< HEAD
MAX_NODES = 1000000
SUIT_ORDER = ['s', 'h', 'd', 'c']
=======
MAX_NODES = 100000000
SUIT_ORDER = ['s', 'h', 'd', 'c']

MUSIC_PATH = os.path.join(BASE_DIR, "Chow Yun Fat-God of Gamblers OST.mp3")
SAVE_PATH = os.path.join(BASE_DIR, "savegame.json")
>>>>>>> origin/final
