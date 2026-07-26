#!/usr/bin/env python3
# main.py — Smart Mirror Entry Point
# Run with: python main.py
# Make sure venv is active: source venv/bin/activate

import sys
import os
import time
import pygame
import cv2
import numpy as np

# ── Path setup ────────────────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, FULLSCREEN,
    CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS,
    FLIP_CAMERA, COLOR_BG, COLOR_TEXT_SECONDARY, FONT_TINY
)
from core.hand_cursor import HandCursor
from core.ui import draw_text, draw_spinner
from screens.profile_screen import ProfileScreen
from screens.home_screen import HomeScreen


# ── Lazy module imports (only loaded when needed) ─────────────────────
def load_module(module_id, screen, profile):
    if module_id == "skin":
        from modules.skin_analysis import SkinAnalysisModule
        return SkinAnalysisModule(screen, profile)
    elif module_id == "gym":
        from modules.gym_posture import GymPostureModule
        return GymPostureModule(screen, profile)
    elif module_id == "diet":
        from modules.diet_plan import DietPlanModule
        return DietPlanModule(screen, profile)
    elif module_id == "dash":
        from modules.dashboard import DashboardModule
        return DashboardModule(screen, profile)
    elif module_id == "overview":
        from modules.daily_overview import DailyOverviewModule
        return DailyOverviewModule(screen, profile)
    return None


# ── Camera setup ──────────────────────────────────────────────────────
def open_camera():
    """Try to open Pi Camera or USB cam. Returns cv2.VideoCapture."""
    # Try picamera2 first (Pi Camera Module v2/v3)
    try:
        from picamera2 import Picamera2
        from picamera2.outputs import FileOutput
        import io

        # We'll use picamera2 via a cv2-compatible wrapper
        # Actually easier to use v4l2 through OpenCV for Pi Cam too
        raise ImportError("Use OpenCV path for simplicity")
    except Exception:
        pass

    # OpenCV path (works for USB cam and Pi Cam via v4l2)
    for idx in [CAMERA_INDEX, 0, 1, 2]:
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
            # Pi Camera: try V4L2 backend
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            print(f"[Camera] Opened camera index {idx}")
            return cap

    print("[Camera] WARNING: No camera found — using blank frames")
    return None


# ── Main ──────────────────────────────────────────────────────────────
def main():
    pygame.init()
    pygame.display.set_caption("Smart Mirror")

    # Hide mouse cursor (we use hand cursor)
    pygame.mouse.set_visible(False)

    # Display
    flags = pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF if FULLSCREEN else 0
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)
    clock = pygame.time.Clock()

    # Camera
    cap = open_camera()
    blank_frame = np.zeros((CAMERA_HEIGHT, CAMERA_WIDTH, 3), dtype=np.uint8)

    # Hand cursor
    cursor = HandCursor()

    # App state
    APP_STATE = "profile"   # profile → home → module
    profile = None
    home = None
    active_module = None
    active_module_id = None

    # Profile screen
    profile_screen = ProfileScreen(screen)

    # ── Loading splash ────────────────────────────────────────────────
    screen.fill(COLOR_BG)
    draw_text(screen, "Smart Mirror", SCREEN_WIDTH//2, SCREEN_HEIGHT//2-60,
              size=64, bold=True, center=True)
    draw_text(screen, "Initialising camera and hand tracking…",
              SCREEN_WIDTH//2, SCREEN_HEIGHT//2+20,
              size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)
    pygame.display.flip()
    time.sleep(0.8)

    # ── Main loop ─────────────────────────────────────────────────────
    running = True
    while running:
        dt = clock.tick(FPS)

        # ---- Read camera frame ----
        if cap and cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                frame = blank_frame.copy()
            elif FLIP_CAMERA:
                frame = cv2.flip(frame, 1)
        else:
            frame = blank_frame.copy()

        # ---- Hand cursor update ----
        cx, cy, is_clicking, click_fired, go_back, go_home = cursor.update(frame)

        # Go home gesture
        if go_home and APP_STATE == "module":
            if active_module:
                active_module.release()
                active_module = None
            APP_STATE = "home"

        # ---- Event handling ----
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                # Fallback keyboard navigation
                if event.key == pygame.K_BACKSPACE and APP_STATE == "module":
                    if active_module:
                        active_module.release()
                        active_module = None
                    APP_STATE = "home"
                if event.key == pygame.K_h and APP_STATE != "profile":
                    if active_module:
                        active_module.release()
                        active_module = None
                    APP_STATE = "home"

            # Pass events to profile screen for keyboard input
            if APP_STATE == "profile":
                profile_screen.handle_event(event)

        # ---- State machine ----
        if APP_STATE == "profile":
            result = profile_screen.update(cx, cy, click_fired, go_back)
            profile_screen.draw(cx, cy)
            if result is not None:
                profile = result
                home = HomeScreen(screen, profile)
                APP_STATE = "home"

        elif APP_STATE == "home":
            selected = home.update(cx, cy, click_fired, go_back)
            home.draw(cx, cy)
            if selected:
                # Show brief loading screen
                screen.fill(COLOR_BG)
                draw_text(screen, "Loading…", SCREEN_WIDTH//2,
                          SCREEN_HEIGHT//2, size=32,
                          color=COLOR_TEXT_SECONDARY, center=True)
                pygame.display.flip()

                mod = load_module(selected, screen, profile)
                if mod:
                    active_module = mod
                    active_module_id = selected
                    APP_STATE = "module"

        elif APP_STATE == "module":
            if active_module:
                result = active_module.update(frame, cx, cy, click_fired, go_back)
                active_module.draw(frame, cx, cy)

                if result == "back":
                    active_module.release()
                    active_module = None
                    APP_STATE = "home"

        # ---- Draw hand cursor on top of everything ----
        cursor.draw_cursor(screen, pygame)

        # ---- FPS debug (comment out for production) ----
        draw_text(screen, f"{cursor.fps:.0f} fps | {'✋' if cursor.hand_detected else '   '}",
                  SCREEN_WIDTH - 140, SCREEN_HEIGHT - 32,
                  size=FONT_TINY, color=(180, 180, 185))

        pygame.display.flip()

    # ── Cleanup ───────────────────────────────────────────────────────
    if active_module:
        active_module.release()
    cursor.release()
    if cap:
        cap.release()
    pygame.quit()
    print("Smart Mirror closed cleanly.")
    sys.exit(0)


if __name__ == "__main__":
    main()
