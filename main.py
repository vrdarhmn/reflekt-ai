#!/usr/bin/env python3
# main.py — Smart Mirror Entry Point

import sys
import os
import io
import time
import shutil
import typing
import subprocess
import pygame
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, FULLSCREEN,
    CAMERA_WIDTH, CAMERA_HEIGHT, CAMERA_FPS,
    CAMERA_SOURCE, CAMERA_INDEX, ROTATE_PI_CAMERA,
    PAUSE_CURSOR_WHILE_TRACKING, MOUSE_FALLBACK,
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
class PiCameraStream:
    """Pi Camera through `rpicam-vid`, read as a stream of JPEG frames."""

    def __init__(self):

        self.command = [
            "rpicam-vid",
            "-t", "0",
            "--nopreview",
            "--inline",

            "--width", str(CAMERA_WIDTH),
            "--height", str(CAMERA_HEIGHT),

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

        if self.process.stdout is None:
            raise RuntimeError("rpicam-vid gave no video stream")
        # Popen with bufsize > 0 gives a buffered reader, which has read1()
        self.stdout = typing.cast(io.BufferedReader, self.process.stdout)

        self.buffer = b""

    def isOpened(self):
        return self.process.poll() is None

    def read(self):

        while True:

            chunk = self.stdout.read1(1024)

            if not chunk:
                # rpicam-vid stopped: don't spin forever
                return False, None

            self.buffer += chunk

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

                    if ROTATE_PI_CAMERA:
                        # upside-down camera fix
                        frame = cv2.rotate(frame, cv2.ROTATE_180)

                    return True, frame

    def release(self):

        try:
            self.process.terminate()
        except Exception:
            pass


class FileCamera:
    """A photo or video file that stands in for the camera (testing and demos)."""

    IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

    def __init__(self, path):
        self.path = path
        self.image = None
        self.video = None
        if path.lower().endswith(self.IMAGE_EXTS):
            self.image = cv2.imread(path)
        else:
            self.video = cv2.VideoCapture(path)
        self._last_read = 0.0

    def isOpened(self):
        if self.image is not None:
            return True
        return self.video is not None and self.video.isOpened()

    def read(self):
        if self.image is not None:
            return True, self.image.copy()
        if self.video is None:
            return False, None
        ok, frame = self.video.read()
        if not ok:
            # loop the video
            self.video.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.video.read()
        return ok, frame

    def release(self):
        if self.video is not None:
            self.video.release()


def _open_webcam(index):
    # DirectShow opens much faster than the default backend on Windows
    backend = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
    cap = cv2.VideoCapture(index, backend)
    if not cap.isOpened():
        cap = cv2.VideoCapture(index)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, CAMERA_FPS)
        print(f"[Camera] Webcam {index} opened")
        return cap
    print(f"[Camera] Could not open webcam {index}; running without a camera")
    return None


def open_camera():
    """Pick the camera from config.CAMERA_SOURCE (or the REFLEKT_CAMERA variable)."""

    source = str(CAMERA_SOURCE).strip()

    if source and os.path.isfile(source):
        print(f"[Camera] Using file as camera: {source}")
        return FileCamera(source)

    if source.isdigit():
        return _open_webcam(int(source))

    if source == "pi" or (source == "auto" and shutil.which("rpicam-vid")):
        return PiCameraStream()

    if source not in ("", "auto"):
        print(f"[Camera] '{source}' is not a file or webcam number; trying the webcam")

    return _open_webcam(CAMERA_INDEX)


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────
def _tracking_busy(module_id, module):
    """True while a module is busy with its own camera tracking."""
    state = getattr(module, "state", None)
    return (module_id == "skin" and state == "scanning") or \
           (module_id == "gym" and state == "workout")


def _idle_on_menu(module_id, module):
    """True when a camera module is just sitting on a menu or result screen."""
    state = getattr(module, "state", None)
    if module_id == "skin":
        return state == "results"
    if module_id == "gym":
        return state in ("select", "done")
    return False


def main(on_frame=None):
    """
    Run the mirror. `on_frame(app)` is an optional hook called once per frame
    (used by the automatic tests); return False from it to stop.
    """

    pygame.init()

    pygame.display.set_caption("Reflekt AI — Smart Mirror")

    if FULLSCREEN:
        flags = pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF
    else:
        # A 1920x1080 window scaled down to fit a laptop screen
        flags = pygame.SCALED | pygame.RESIZABLE

    screen = pygame.display.set_mode(
        (SCREEN_WIDTH, SCREEN_HEIGHT),
        flags
    )

    pygame.mouse.set_visible(False)

    clock = pygame.time.Clock()

    cap = open_camera()

    blank_frame = np.zeros(
        (CAMERA_HEIGHT, CAMERA_WIDTH, 3),
        dtype=np.uint8
    )

    cursor = HandCursor()

    app = {
        "state": "profile",
        "profile": None,
        "home": None,
        "module": None,
        "module_id": None,
        "screen": screen,
        "frame_no": 0,
    }

    last_action_time = time.time()
    MODULE_TIMEOUT = 45   # seconds idle on a camera module's menu → home

    mouse_pos = None
    mouse_until = 0.0     # the mouse steers the cursor until this time

    profile_screen = ProfileScreen(screen)

    def leave_module():
        if app["module"]:
            try:
                app["module"].release()
            except Exception:
                pass
        app["module"] = None
        app["module_id"] = None
        app["state"] = "home"

    # Splash
    screen.fill(COLOR_BG)

    draw_text(
        screen,
        "Reflekt AI",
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

    if on_frame is None:
        time.sleep(0.8)

    running = True

    while running:

        clock.tick(FPS)

        # Camera
        frame = None

        if cap and cap.isOpened():

            ret, frame = cap.read()

            if not ret:
                frame = None

        if frame is None:
            frame = blank_frame.copy()

        # Hand cursor (can be paused on a slow Pi while a module tracks)
        paused = PAUSE_CURSOR_WHILE_TRACKING and app["state"] == "module" and \
            _tracking_busy(app["module_id"], app["module"])

        if not paused:

            cx, cy, is_clicking, click_fired, go_back, go_home = cursor.update(frame)

        else:

            cx = SCREEN_WIDTH // 2
            cy = SCREEN_HEIGHT // 2

            is_clicking = False
            click_fired = False
            go_back = False
            go_home = False

        # Events: keyboard and mouse backups
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                typing = app["state"] == "profile" and profile_screen.state != "select"

                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()

                elif event.key == pygame.K_BACKSPACE and app["state"] == "module":
                    go_back = True

                elif event.key == pygame.K_h and not typing:
                    go_home = True

            if MOUSE_FALLBACK:

                if event.type == pygame.MOUSEMOTION:
                    mouse_pos = event.pos
                    mouse_until = time.time() + 3.0

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = event.pos
                    mouse_until = time.time() + 3.0
                    if event.button == 1:
                        click_fired = True
                    elif event.button == 3:
                        go_back = True

            if app["state"] == "profile":
                profile_screen.handle_event(event)

        if MOUSE_FALLBACK and mouse_pos and time.time() < mouse_until:
            cx, cy = mouse_pos
            cursor.cursor_x, cursor.cursor_y = cx, cy
            cursor._raw_x, cursor._raw_y = cx, cy

        if click_fired or go_back or go_home:
            last_action_time = time.time()

        # Open palm (or H) → home screen from inside a module
        if go_home and app["state"] == "module":
            leave_module()
            go_back = False

        # ─────────────────────────────────────────────
        # PROFILE
        # ─────────────────────────────────────────────
        if app["state"] == "profile":

            result = profile_screen.update(
                cx,
                cy,
                click_fired,
                go_back
            )

            profile_screen.draw(cx, cy)

            if result is not None:

                app["profile"] = result

                app["home"] = HomeScreen(screen, result)

                app["state"] = "home"

        # ─────────────────────────────────────────────
        # HOME
        # ─────────────────────────────────────────────
        elif app["state"] == "home":

            selected = app["home"].update(
                cx,
                cy,
                click_fired,
                go_back
            )

            app["home"].draw(cx, cy)

            if selected == "switch_user":

                profile_screen = ProfileScreen(screen)
                app["profile"] = None
                app["state"] = "profile"

            elif selected:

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

                mod = load_module(selected, screen, app["profile"])

                if mod:

                    app["module"] = mod
                    app["module_id"] = selected

                    last_action_time = time.time()

                    app["state"] = "module"

        # ─────────────────────────────────────────────
        # MODULE
        # ─────────────────────────────────────────────
        elif app["state"] == "module":

            # Back to home after a while idle on a camera module's menu,
            # but never in the middle of a scan or a workout
            if _idle_on_menu(app["module_id"], app["module"]) and \
                    time.time() - last_action_time > MODULE_TIMEOUT:

                print("[Module] Idle timeout, back to home")

                leave_module()

            if app["module"]:

                result = app["module"].update(
                    frame,
                    cx,
                    cy,
                    click_fired,
                    go_back
                )

                app["module"].draw(
                    frame,
                    cx,
                    cy
                )

                if result == "back":
                    leave_module()

            if app["state"] == "home":
                app["home"].draw(cx, cy)

        # Draw cursor
        if not paused:
            cursor.draw_cursor(screen, pygame)

        # FPS
        draw_text(
            screen,
            f"{cursor.fps:.0f} fps | {'hand' if cursor.hand_detected else '    '}",
            SCREEN_WIDTH - 140,
            SCREEN_HEIGHT - 32,
            size=FONT_TINY,
            color=(180, 180, 185)
        )

        pygame.display.flip()

        app["frame_no"] += 1

        if on_frame is not None and on_frame(app) is False:
            running = False

    # Cleanup
    if app["module"]:

        try:
            app["module"].release()
        except Exception:
            pass

    try:
        cursor.release()
    except Exception:
        pass

    if cap:

        try:
            cap.release()
        except Exception:
            pass

    pygame.quit()

    print("Smart Mirror closed cleanly.")

    return app


if __name__ == "__main__":
    main()
    sys.exit(0)
