# config.py — Central configuration for Smart Mirror
# Edit these values to match your hardware setup

# Display
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FPS = 30
FULLSCREEN = True          # Set False for development/testing

# Camera
CAMERA_INDEX = 0           # Try 0 or 1 if camera doesn't open
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30
FLIP_CAMERA = True         # Mirror flip (True for a real mirror experience)

# Hand cursor sensitivity
CURSOR_SMOOTHING = 0.75    # 0.0 = no smoothing, 0.9 = very smooth (laggy)
CLICK_HOLD_FRAMES = 8      # Frames index+middle must be up to register a click
CURSOR_SIZE = 20
CURSOR_COLOR = (255, 255, 255)      # White
CURSOR_CLICK_COLOR = (100, 200, 255) # Light blue on click

# UI Theme — Apple minimal white
COLOR_BG = (245, 245, 247)          # Off-white background
COLOR_CARD = (255, 255, 255)        # Pure white cards
COLOR_ACCENT = (0, 122, 255)        # Apple blue
COLOR_ACCENT2 = (52, 199, 89)       # Apple green
COLOR_ACCENT3 = (255, 59, 48)       # Apple red
COLOR_TEXT_PRIMARY = (29, 29, 31)   # Near-black
COLOR_TEXT_SECONDARY = (110, 110, 115) # Gray
COLOR_SHADOW = (0, 0, 0, 30)        # Subtle shadow
CORNER_RADIUS = 18
FONT_LARGE = 52
FONT_MEDIUM = 32
FONT_SMALL = 22
FONT_TINY = 16

# Data storage
DATA_DIR = "data/profiles"
GUEST_SESSION_FILE = "data/guest_session.json"

# Modules
MODULES = [
    {"id": "skin",    "label": "Skin Analysis",     "icon": "✦", "color": (255, 149, 0)},
    {"id": "gym",     "label": "Gym & Posture",      "icon": "◈", "color": (52, 199, 89)},
    {"id": "diet",    "label": "Diet Plan",          "icon": "❋", "color": (0, 122, 255)},
    {"id": "dash",    "label": "My Progress",        "icon": "◎", "color": (175, 82, 222)},
    {"id": "weather", "label": "Daily Overview",     "icon": "◐", "color": (100, 200, 255)},
]
