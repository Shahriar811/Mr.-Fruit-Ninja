"""
constants.py — All tunable game constants for Fruit Ninja.
"""

# ──────────────────────────────────────────────
# Display
# ──────────────────────────────────────────────
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
WINDOW_TITLE = "🍉 Fruit Ninja — Hand Tracked"

# ──────────────────────────────────────────────
# Physics
# ──────────────────────────────────────────────
GRAVITY = 0.35                    # pixels/frame² downward
FRUIT_MIN_VY = 1.0                # minimum downward fall speed (positive = down)
FRUIT_MAX_VY = 4.0                # maximum downward fall speed
FRUIT_MIN_VX = -4.0               # horizontal speed range
FRUIT_MAX_VX = 4.0
FRUIT_ROTATION_SPEED_MIN = -5.0   # degrees/frame
FRUIT_ROTATION_SPEED_MAX = 5.0
FRUIT_RADIUS = 40                 # base radius in pixels
FRUIT_HIT_RADIUS = 45             # slightly larger for forgiving collision

# ──────────────────────────────────────────────
# Spawning
# ──────────────────────────────────────────────
SPAWN_INTERVAL_START = 1.8        # seconds between spawns at game start
SPAWN_INTERVAL_MIN = 0.6          # minimum spawn interval (max difficulty)
SPAWN_RAMP_TIME = 90.0            # seconds to reach max difficulty
SPAWN_BATCH_MIN = 1               # min fruits per spawn wave
SPAWN_BATCH_MAX_START = 2         # max fruits per wave at start
SPAWN_BATCH_MAX_END = 5           # max fruits per wave at max difficulty
BOMB_CHANCE_START = 0.05          # 5% chance of bomb at start
BOMB_CHANCE_MAX = 0.20            # 20% chance at max difficulty

# ──────────────────────────────────────────────
# Gameplay
# ──────────────────────────────────────────────
MAX_LIVES = 3
COMBO_WINDOW = 0.5                # seconds to chain slices into a combo
MISS_ZONE_Y = SCREEN_HEIGHT + 80  # fruit below this = missed

# ──────────────────────────────────────────────
# Blade Trail
# ──────────────────────────────────────────────
TRAIL_MAX_LENGTH = 20             # number of points to keep
TRAIL_MAX_WIDTH = 12              # pixels at the tip
TRAIL_MIN_WIDTH = 2               # pixels at the tail
TRAIL_MIN_SPEED = 8.0             # min finger speed to draw trail (px/frame)
TRAIL_COLOR_CORE = (255, 255, 255)
TRAIL_COLOR_GLOW = (100, 180, 255)
TRAIL_GLOW_WIDTH_EXTRA = 8       # extra pixels for glow layer

# ──────────────────────────────────────────────
# Particles
# ──────────────────────────────────────────────
PARTICLE_COUNT_MIN = 15
PARTICLE_COUNT_MAX = 25
PARTICLE_SPEED_MIN = 2.0
PARTICLE_SPEED_MAX = 8.0
PARTICLE_LIFETIME_MIN = 0.4      # seconds
PARTICLE_LIFETIME_MAX = 1.0
PARTICLE_RADIUS_MIN = 3
PARTICLE_RADIUS_MAX = 8

# ──────────────────────────────────────────────
# Screen Shake
# ──────────────────────────────────────────────
SHAKE_SLICE_INTENSITY = 5         # pixels for fruit slice
SHAKE_SLICE_DURATION = 0.15       # seconds
SHAKE_BOMB_INTENSITY = 25         # pixels for bomb hit
SHAKE_BOMB_DURATION = 0.5

# ──────────────────────────────────────────────
# Colors — Fruit Palette
# ──────────────────────────────────────────────
FRUIT_TYPES = {
    "watermelon": {
        "outer": (34, 120, 34),
        "inner": (220, 40, 40),
        "detail": (30, 30, 30),       # seeds
        "juice": (220, 40, 40),
    },
    "orange": {
        "outer": (240, 150, 20),
        "inner": (255, 200, 80),
        "detail": (255, 220, 140),     # segments
        "juice": (255, 165, 0),
    },
    "apple": {
        "outer": (200, 30, 30),
        "inner": (245, 235, 200),
        "detail": (100, 60, 30),       # seed core
        "juice": (200, 30, 30),
    },
    "banana": {
        "outer": (240, 220, 50),
        "inner": (255, 250, 200),
        "detail": (140, 110, 40),      # tips
        "juice": (240, 220, 50),
    },
    "kiwi": {
        "outer": (120, 90, 50),
        "inner": (120, 200, 80),
        "detail": (30, 30, 30),        # seeds
        "juice": (120, 200, 80),
    },
}

BOMB_COLORS = {
    "outer": (50, 50, 50),
    "inner": (30, 30, 30),
    "fuse": (255, 100, 30),
    "spark": (255, 255, 100),
}

# ──────────────────────────────────────────────
# Background
# ──────────────────────────────────────────────
BG_COLOR_TOP = (10, 5, 30)           # deep indigo
BG_COLOR_BOTTOM = (30, 15, 60)       # dark purple

# ──────────────────────────────────────────────
# HUD
# ──────────────────────────────────────────────
HUD_FONT_SIZE = 36
HUD_COMBO_FONT_SIZE = 64
HUD_COLOR = (255, 255, 255)
HUD_COMBO_COLOR = (255, 220, 50)
HUD_HEART_COLOR = (220, 40, 60)
HUD_HEART_LOST_COLOR = (80, 40, 50)

# ──────────────────────────────────────────────
# Hand Tracker
# ──────────────────────────────────────────────
CAMERA_INDEX = 0
HAND_DETECTION_CONFIDENCE = 0.7
HAND_TRACKING_CONFIDENCE = 0.5
HAND_MAX_HANDS = 1

# ──────────────────────────────────────────────
# Menu / Game Over
# ──────────────────────────────────────────────
TITLE_FONT_SIZE = 96
SUBTITLE_FONT_SIZE = 32
GAMEOVER_FONT_SIZE = 72
