# core/hand_cursor.py — Ultra responsive Pi5 hand cursor

import cv2
import mediapipe as mp
import numpy as np
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    CLICK_HOLD_FRAMES,
    GESTURE_HOLD_FRAMES,
    CURSOR_SIZE,
    CURSOR_COLOR,
    CURSOR_CLICK_COLOR
)


class HandCursor:

    def __init__(self):

        self.mp_hands = mp.solutions.hands

        # SPEED OPTIMIZED
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.5
        )

        self.mp_draw = mp.solutions.drawing_utils

        # Cursor
        self.cursor_x = SCREEN_WIDTH // 2
        self.cursor_y = SCREEN_HEIGHT // 2

        self._raw_x = self.cursor_x
        self._raw_y = self.cursor_y

        # Gesture state
        self.is_clicking = False
        self.click_just_fired = False

        self.go_back = False
        self.go_home = False

        self._click_counter = 0
        self._fist_counter = 0
        self._palm_counter = 0

        # FPS
        self._prev_time = time.time()
        self.fps = 0

        # Debug
        self.last_landmarks = None
        self.hand_detected = False

    # ─────────────────────────────────────────────
    # Main update
    # ─────────────────────────────────────────────
    def update(self, frame):

        self.click_just_fired = False
        self.go_back = False
        self.go_home = False

        # SMALLER FRAME = FASTER
        small = cv2.resize(frame, (320, 240))

        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

        rgb.flags.writeable = False

        results = self.hands.process(rgb)

        rgb.flags.writeable = True

        # FPS
        now = time.time()

        self.fps = 1.0 / max(now - self._prev_time, 1e-5)

        self._prev_time = now

        if not results.multi_hand_landmarks:

            self.hand_detected = False
            self.last_landmarks = None

            self._click_counter = 0
            self._fist_counter = 0
            self._palm_counter = 0
            self.is_clicking = False

            return (
                self.cursor_x,
                self.cursor_y,
                False,
                False,
                False,
                False
            )

        self.hand_detected = True

        lm = results.multi_hand_landmarks[0]

        self.last_landmarks = lm

        # Finger checks
        def tip_up(tip_id, pip_id):
            return lm.landmark[tip_id].y < lm.landmark[pip_id].y

        # Thumb is out when its tip is farther from the pinky knuckle than
        # its middle joint is. Works for left and right hands alike (the old
        # x-comparison only worked for one hand, so a fist often wasn't seen).
        def dist(a, b):
            pa, pb = lm.landmark[a], lm.landmark[b]
            return ((pa.x - pb.x) ** 2 + (pa.y - pb.y) ** 2) ** 0.5

        thumb_up = dist(4, 17) > dist(3, 17)   # fist ≈ 0.7, thumb out ≈ 1.2+

        index_up = tip_up(8, 6)
        middle_up = tip_up(12, 10)
        ring_up = tip_up(16, 14)
        pinky_up = tip_up(20, 18)

        fingers_up = sum([
            index_up,
            middle_up,
            ring_up,
            pinky_up
        ])

        # Gestures
        v_sign = (
            index_up and middle_up
            and not ring_up
            and not pinky_up
        )

        fist = fingers_up == 0 and not thumb_up

        open_palm = fingers_up == 4

        # Cursor position
        ix = 1.0 - lm.landmark[8].x
        iy = lm.landmark[8].y

        margin = 0.05

        ix = np.clip(
            (ix - margin) / (1 - 2 * margin),
            0.0,
            1.0
        )

        iy = np.clip(
            (iy - margin) / (1 - 2 * margin),
            0.0,
            1.0
        )

        target_x = int(ix * SCREEN_WIDTH)
        target_y = int(iy * SCREEN_HEIGHT)

        # MUCH LOWER SMOOTHING
        # This is the biggest latency fix
        s = 0.45

        self._raw_x = s * self._raw_x + (1 - s) * target_x
        self._raw_y = s * self._raw_y + (1 - s) * target_y

        self.cursor_x = int(self._raw_x)
        self.cursor_y = int(self._raw_y)

        # Click logic
        if v_sign:
            self._click_counter += 1
        else:
            self._click_counter = 0

        was_clicking = self.is_clicking

        self.is_clicking = (
            self._click_counter >= CLICK_HOLD_FRAMES
        )

        if self.is_clicking and not was_clicking:
            self.click_just_fired = True

        # Back and home must be held for GESTURE_HOLD_FRAMES and fire once,
        # like a click, so a hand that only looks like a fist or a palm for a
        # moment doesn't throw the user out of a scan or a workout.
        self._fist_counter = self._fist_counter + 1 if fist else 0
        self._palm_counter = self._palm_counter + 1 if open_palm else 0

        self.go_back = self._fist_counter == GESTURE_HOLD_FRAMES
        self.go_home = self._palm_counter == GESTURE_HOLD_FRAMES

        return (
            self.cursor_x,
            self.cursor_y,
            self.is_clicking,
            self.click_just_fired,
            self.go_back,
            self.go_home
        )

    # ─────────────────────────────────────────────
    # Draw cursor
    # ─────────────────────────────────────────────
    def draw_cursor(self, surface, pygame):

        import pygame as pg

        cx, cy = self.cursor_x, self.cursor_y

        if not self.hand_detected:

            pg.draw.circle(
                surface,
                (180, 180, 180),
                (cx, cy),
                CURSOR_SIZE,
                2
            )

            return

        color = (
            CURSOR_CLICK_COLOR
            if self.is_clicking
            else CURSOR_COLOR
        )

        pg.draw.circle(
            surface,
            color,
            (cx, cy),
            CURSOR_SIZE,
            3
        )

        pg.draw.circle(
            surface,
            color,
            (cx, cy),
            4
        )

    # ─────────────────────────────────────────────
    # Cleanup
    # ─────────────────────────────────────────────
    def release(self):

        try:

            if self.hands:
                self.hands.close()
                self.hands = None

        except Exception as e:

            print(f"[HandCursor] Release warning: {e}")