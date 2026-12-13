#!/usr/bin/env python3
# main.py — Smart Mirror Entry Point

import sys
import os
import time
import subprocess
import pygame
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, FULLSCREEN,
    CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS,
    COLOR_BG, COLOR_TEXT_SECONDARY, FONT_TINY
)

from core.hand_cursor import HandCursor
from core.ui import draw_text
from screens.profile_screen import ProfileScreen
from screens.home_screen import HomeScreen


# ─────────────────────────────────────────────────────────────
# Modules
# ─────────────────────────────────────────────────────────────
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


# ─────────────────────────────────────────────────────────────
# Camera
# ─────────────────────────────────────────────────────────────
def open_camera():

    class PiCameraStream:

        def __init__(self):

            self.command = [
                "rpicam-vid",
                "-t", "0",
                "--nopreview",
                "--inline",

                "--width", "640",
                "--height", "480",

                "--framerate", "40",

                "--buffer-count", "1",

                "--codec", "mjpeg",

                "--quality", "18",

                "-o", "-"
            ]

            print("[Camera] Starting Pi Camera stream...")

            self.process = subprocess.Popen(
                self.command,
                stdout=subprocess.PIPE,
                bufsize=10**8
            )

            self.buffer = b""

        def isOpened(self):
            return True

        def read(self):

            while True:

                self.buffer += self.process.stdout.read1(1024)

                start = self.buffer.find(b'\xff\xd8')
                end = self.buffer.find(b'\xff\xd9')

                if start != -1 and end != -1:

                    jpg = self.buffer[start:end + 2]
                    self.buffer = self.buffer[end + 2:]

                    frame = cv2.imdecode(
                        np.frombuffer(jpg, dtype=np.uint8),
                        cv2.IMREAD_COLOR
                    )

                    if frame is not None:

                        # upside-down camera fix
                        frame = cv2.rotate(frame, cv2.ROTATE_180)

                        return True, frame

        def release(self):

            try:
                self.process.terminate()
            except:
                pass

    return PiCameraStream()


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────
def main():

    pygame.init()

    pygame.display.set_caption("Smart Mirror")

    pygame.mouse.set_visible(False)

    flags = pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF if FULLSCREEN else 0

    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT),
        flags
    )

    clock = pygame.time.Clock()

    cap = open_camera()

    blank_frame = np.zeros(
        (CAMERA_HEIGHT, CAMERA_WIDTH, 3),
        dtype=np.uint8
    )

    cursor = HandCursor()

    cursor_enabled = True

    APP_STATE = "profile"

    profile = None
    home = None

    active_module = None
    active_module_id = None

    module_start_time = 0
    MODULE_TIMEOUT = 45

    profile_screen = ProfileScreen(screen)

    # Splash
    screen.fill(COLOR_BG)

    draw_text(
        screen,
        "Smart Mirror",
        SCREEN_WIDTH // 2,
        SCREEN_HEIGHT // 2 - 60,
        size=64,
        bold=True,
        center=True
    )

    draw_text(
        screen,
        "Initialising system...",
        SCREEN_WIDTH // 2,
        SCREEN_HEIGHT // 2 + 20,
        size=FONT_TINY,
        color=COLOR_TEXT_SECONDARY,
        center=True
    )

    pygame.display.flip()

    time.sleep(0.8)

    running = True

    while running:

        dt = clock.tick(FPS)

        # Camera
        if cap and cap.isOpened():

            ret, frame = cap.read()

            if not ret:
                frame = blank_frame.copy()

        else:
            frame = blank_frame.copy()

        # Cursor
        if cursor_enabled:

            cx, cy, is_clicking, click_fired, go_back, go_home = cursor.update(frame)

        else:

            cx = SCREEN_WIDTH // 2
            cy = SCREEN_HEIGHT // 2

            is_clicking = False
            click_fired = False
            go_back = False
            go_home = False

        # Events
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                if event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()

                if event.key == pygame.K_BACKSPACE and APP_STATE == "module":

                    if active_module:

                        try:
                            active_module.release()
                        except:
                            pass

                        active_module = None

                    cursor_enabled = True

                    APP_STATE = "home"

            if APP_STATE == "profile":
                profile_screen.handle_event(event)

        # ─────────────────────────────────────────────
        # PROFILE
        # ─────────────────────────────────────────────
        if APP_STATE == "profile":

            result = profile_screen.update(
                cx,
                cy,
                click_fired,
                go_back
            )

            profile_screen.draw(cx, cy)

            if result is not None:

                profile = result

                home = HomeScreen(screen, profile)

                APP_STATE = "home"

        # ─────────────────────────────────────────────
        # HOME
        # ─────────────────────────────────────────────
        elif APP_STATE == "home":

            selected = home.update(
                cx,
                cy,
                click_fired,
                go_back
            )

            home.draw(cx, cy)

            if selected:

                screen.fill(COLOR_BG)

                draw_text(
                    screen,
                    "Loading...",
                    SCREEN_WIDTH // 2,
                    SCREEN_HEIGHT // 2,
                    size=32,
                    color=COLOR_TEXT_SECONDARY,
                    center=True
                )

                pygame.display.flip()

                mod = load_module(selected, screen, profile)

                if mod:

                    active_module = mod
                    active_module_id = selected

                    module_start_time = time.time()

                    # ONLY disable cursor for camera-heavy modules
                    if selected in ["gym", "skin"]:
                        cursor_enabled = False
                    else:
                        cursor_enabled = True

                    APP_STATE = "module"

        # ─────────────────────────────────────────────
        # MODULE
        # ─────────────────────────────────────────────
        elif APP_STATE == "module":

            # Auto timeout ONLY for camera-heavy modules
            if active_module_id in ["gym", "skin"]:

                if time.time() - module_start_time > MODULE_TIMEOUT:

                    print("[Module] Timeout return to home")

                    try:
                        active_module.release()
                    except:
                        pass

                    active_module = None

                    cursor_enabled = True

                    APP_STATE = "home"

            if active_module:

                result = active_module.update(
                    frame,
                    cx,
                    cy,
                    click_fired,
                    go_back
                )

                active_module.draw(
                    frame,
                    cx,
                    cy
                )

                if result == "back":

                    try:
                        active_module.release()
                    except:
                        pass

                    active_module = None

                    cursor_enabled = True

                    APP_STATE = "home"

        # Draw cursor
        if cursor_enabled:
            cursor.draw_cursor(screen, pygame)

        # FPS
        draw_text(
            screen,
            f"{cursor.fps:.0f} fps | {'✋' if cursor.hand_detected else '   '}",
            SCREEN_WIDTH - 140,
            SCREEN_HEIGHT - 32,
            size=FONT_TINY,
            color=(180, 180, 185)
        )

        pygame.display.flip()

    # Cleanup
    if active_module:

        try:
            active_module.release()
        except:
            pass

    try:
        cursor.release()
    except:
        pass

    if cap:

        try:
            cap.release()
        except:
            pass

    pygame.quit()

    print("Smart Mirror closed cleanly.")

    sys.exit(0)


if __name__ == "__main__":
    main()