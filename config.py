# config.py — Central configuration for Smart Mirror
# Edit these values to match your hardware setup

import os
import sys

# True on the Raspberry Pi (Linux), False on a Windows/Mac laptop
ON_PI = sys.platform.startswith("linux")

# Display
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FPS = 30
FULLSCREEN = ON_PI         # Fullscreen on the mirror, a scaled window on a laptop

# Camera
# "auto" = Pi Camera if rpicam-vid exists, otherwise the webcam at CAMERA_INDEX.
# Also accepts a webcam number ("1") or a photo/video file to use as a pretend
# camera, e.g.  set REFLEKT_CAMERA=samples\face.jpg
CAMERA_SOURCE = os.environ.get("REFLEKT_CAMERA", "auto")
CAMERA_INDEX = 0           # Try 0 or 1 if camera doesn't open
ROTATE_PI_CAMERA = True    # The Pi Camera is mounted upside down in the mirror

# Hand tracking costs CPU. On a slow Pi set this True to pause the hand cursor
# while the skin scan or a workout set is running (a fist still can't exit then).
PAUSE_CURSOR_WHILE_TRACKING = False

# Mouse works as a backup pointer: left click = click, right click = back
MOUSE_FALLBACK = True
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30
FLIP_CAMERA = True         # Mirror flip (True for a real mirror experience)

# Hand cursor sensitivity
CURSOR_SMOOTHING = 0.75    # 0.0 = no smoothing, 0.9 = very smooth (laggy)
CLICK_HOLD_FRAMES = 8      # Frames index+middle must be up to register a click
GESTURE_HOLD_FRAMES = 12   # Frames a fist (back) or open palm (home) must be held
CURSOR_SIZE = 20
CURSOR_COLOR = (0, 255, 255)      # Cyan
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
# Next to this file, so profiles are found whatever folder the app is started from
_HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("REFLEKT_DATA_DIR", os.path.join(_HERE, "data", "profiles"))
GUEST_SESSION_FILE = os.path.join(_HERE, "data", "guest_session.json")

# Modules (screens/home_screen.py has its own copy of this list for the tiles)
MODULES = [
    {"id": "skin",    "label": "Skin Analysis",     "icon": "✦", "color": (255, 149, 0)},
    {"id": "gym",     "label": "Gym & Posture",      "icon": "◈", "color": (52, 199, 89)},
    {"id": "diet",    "label": "Diet Plan",          "icon": "❋", "color": (0, 122, 255)},
    {"id": "dash",    "label": "My Progress",        "icon": "◎", "color": (175, 82, 222)},
    {"id": "overview", "label": "Daily Overview",     "icon": "◐", "color": (100, 200, 255)},
]
