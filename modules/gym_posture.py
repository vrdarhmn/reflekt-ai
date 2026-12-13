# modules/gym_posture.py — Smart Gym & Posture Correction Module
# Uses MediaPipe Pose for real-time body landmark detection
# Tracks: squats, push-ups, shoulder press, bicep curls
# Provides: rep counting, posture feedback, workout tips, rest timer

import cv2
import mediapipe as mp
import numpy as np
import pygame
import time
import math
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_progress_bar, draw_pill, BackButton,
                      draw_status_bar, draw_shadow, Button, get_font)
from core.profiles import add_gym_session


# ------------------------------------------------------------------ #
#  Angle helper                                                         #
# ------------------------------------------------------------------ #
def calc_angle(a, b, c):
    """Angle at joint b, formed by points a-b-c. Returns degrees."""
    a, b, c = np.array(a), np.array(b), np.array(c)
    ba = a - b
    bc = c - b
    cos = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
    return float(np.degrees(np.arccos(np.clip(cos, -1.0, 1.0))))


def lm_to_xy(landmark, w, h):
    return [landmark.x * w, landmark.y * h]


# ------------------------------------------------------------------ #
#  Exercise definitions                                                 #
# ------------------------------------------------------------------ #
EXERCISES = {
    "squat": {
        "label": "Squats",
        "icon": "◈",
        "color": (52, 199, 89),
        "target_reps": 15,
        "tips": [
            "Keep your back straight",
            "Knees should track over toes",
            "Lower until thighs are parallel to ground",
            "Drive through your heels on the way up",
            "Keep core tight throughout",
        ]
    },
    "pushup": {
        "label": "Push-ups",
        "icon": "✦",
        "color": (0, 122, 255),
        "target_reps": 12,
        "tips": [
            "Keep body in a straight plank line",
            "Hands shoulder-width apart",
            "Lower chest to just above floor",
            "Don't flare elbows outward",
            "Breathe in on the way down",
        ]
    },
    "curl": {
        "label": "Bicep Curls",
        "icon": "❋",
        "color": (255, 149, 0),
        "target_reps": 12,
        "tips": [
            "Keep elbows close to your body",
            "Fully extend at the bottom",
            "Squeeze bicep at the top",
            "Control the descent — don't drop",
            "Keep shoulders still",
        ]
    },
    "shoulder_press": {
        "label": "Shoulder Press",
        "icon": "◎",
        "color": (175, 82, 222),
        "target_reps": 10,
        "tips": [
            "Start with elbows at shoulder height",
            "Press straight up overhead",
            "Don't arch your lower back",
            "Lower slowly and controlled",
            "Keep core engaged",
        ]
    },
}


# ------------------------------------------------------------------ #
#  Pose Tracker                                                         #
# ------------------------------------------------------------------ #
class PoseTracker:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=0,        # Lightest for Pi 5
            smooth_landmarks=True,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_style = mp.solutions.drawing_styles

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True
        return results

    def draw_landmarks(self, frame, results):
        if results.pose_landmarks:
            self.mp_draw.draw_landmarks(
                frame,
                results.pose_landmarks,
                self.mp_pose.POSE_CONNECTIONS,
                landmark_drawing_spec=self.mp_draw.DrawingSpec(
                    color=(0, 122, 255), thickness=2, circle_radius=3),
                connection_drawing_spec=self.mp_draw.DrawingSpec(
                    color=(100, 200, 255), thickness=2)
            )
        return frame

    def release(self):
        self.pose.close()


# ------------------------------------------------------------------ #
#  Rep Counter + Posture Checker                                        #
# ------------------------------------------------------------------ #
class ExerciseCounter:
    def __init__(self, exercise_id):
        self.exercise_id = exercise_id
        self.reps = 0
        self.stage = None        # "up" or "down"
        self.feedback = ""
        self.feedback_color = COLOR_ACCENT2
        self.angle = 0.0
        self.posture_ok = True
        self._tip_index = 0
        self._tip_timer = time.time()

    def update(self, landmarks, w, h):
        """Update rep count and posture feedback from pose landmarks."""
        if not landmarks:
            return

        lm = landmarks.landmark
        MP = mp.solutions.pose.PoseLandmark

        try:
            if self.exercise_id == "squat":
                self._update_squat(lm, MP, w, h)
            elif self.exercise_id == "pushup":
                self._update_pushup(lm, MP, w, h)
            elif self.exercise_id == "curl":
                self._update_curl(lm, MP, w, h)
            elif self.exercise_id == "shoulder_press":
                self._update_shoulder_press(lm, MP, w, h)
        except Exception:
            pass

        # Rotate tips every 6 seconds
        if time.time() - self._tip_timer > 6:
            self._tip_index = (self._tip_index + 1) % len(EXERCISES[self.exercise_id]['tips'])
            self._tip_timer = time.time()

    def current_tip(self):
        return EXERCISES[self.exercise_id]['tips'][self._tip_index]

    # ---- Individual exercise logic ---- #

    def _update_squat(self, lm, MP, w, h):
        hip   = lm_to_xy(lm[MP.LEFT_HIP], w, h)
        knee  = lm_to_xy(lm[MP.LEFT_KNEE], w, h)
        ankle = lm_to_xy(lm[MP.LEFT_ANKLE], w, h)

        angle = calc_angle(hip, knee, ankle)
        self.angle = angle

        # A rep is a full squat: down below 100°, then back up past 160°.
        # (It used to count on the way down, so a set "finished" while the
        # person was still at the bottom.)
        if angle < 100:
            self.stage = "down"
        if angle > 160 and self.stage == "down":
            self.reps += 1
        if angle > 160:
            self.stage = "up"

        # Posture checks
        if angle < 80:
            self.feedback = "Too deep — risk of knee strain"
            self.feedback_color = COLOR_ACCENT3
            self.posture_ok = False
        elif self.stage == "down" and angle < 100:
            self.feedback = "Good depth! Drive through heels"
            self.feedback_color = COLOR_ACCENT2
            self.posture_ok = True
        else:
            self.feedback = "Lower until thighs are parallel"
            self.feedback_color = COLOR_ACCENT
            self.posture_ok = True

        # Knee alignment check
        knee_x = lm[MP.LEFT_KNEE].x
        ankle_x = lm[MP.LEFT_ANKLE].x
        if abs(knee_x - ankle_x) > 0.08:
            self.feedback = "Keep knees aligned over toes"
            self.feedback_color = (255, 149, 0)
            self.posture_ok = False

    def _update_pushup(self, lm, MP, w, h):
        shoulder = lm_to_xy(lm[MP.LEFT_SHOULDER], w, h)
        elbow    = lm_to_xy(lm[MP.LEFT_ELBOW], w, h)
        wrist    = lm_to_xy(lm[MP.LEFT_WRIST], w, h)

        angle = calc_angle(shoulder, elbow, wrist)
        self.angle = angle

        if angle > 160:
            self.stage = "up"
        if angle < 90 and self.stage == "up":
            self.stage = "down"
            self.reps += 1

        # Body line check (hip should be aligned)
        hip_y = lm[MP.LEFT_HIP].y
        shoulder_y = lm[MP.LEFT_SHOULDER].y
        ankle_y = lm[MP.LEFT_ANKLE].y

        # Check if body is sagging
        mid_y = (shoulder_y + ankle_y) / 2
        if hip_y > mid_y + 0.06:
            self.feedback = "Keep hips up — don't sag"
            self.feedback_color = COLOR_ACCENT3
            self.posture_ok = False
        elif hip_y < mid_y - 0.06:
            self.feedback = "Lower your hips — don't pike"
            self.feedback_color = (255, 149, 0)
            self.posture_ok = False
        else:
            self.feedback = "Great form! Keep going"
            self.feedback_color = COLOR_ACCENT2
            self.posture_ok = True

    def _update_curl(self, lm, MP, w, h):
        shoulder = lm_to_xy(lm[MP.LEFT_SHOULDER], w, h)
        elbow    = lm_to_xy(lm[MP.LEFT_ELBOW], w, h)
        wrist    = lm_to_xy(lm[MP.LEFT_WRIST], w, h)

        angle = calc_angle(shoulder, elbow, wrist)
        self.angle = angle

        if angle > 150:
            self.stage = "down"
        if angle < 45 and self.stage == "down":
            self.stage = "up"
            self.reps += 1

        # Elbow stability
        elbow_x_delta = abs(lm[MP.LEFT_ELBOW].x - lm[MP.LEFT_SHOULDER].x)
        if elbow_x_delta > 0.12:
            self.feedback = "Keep elbow pinned to your side"
            self.feedback_color = (255, 149, 0)
            self.posture_ok = False
        elif self.stage == "up":
            self.feedback = "Squeeze at the top!"
            self.feedback_color = COLOR_ACCENT2
            self.posture_ok = True
        else:
            self.feedback = "Fully extend at the bottom"
            self.feedback_color = COLOR_ACCENT
            self.posture_ok = True

    def _update_shoulder_press(self, lm, MP, w, h):
        elbow    = lm_to_xy(lm[MP.LEFT_ELBOW], w, h)
        shoulder = lm_to_xy(lm[MP.LEFT_SHOULDER], w, h)
        wrist    = lm_to_xy(lm[MP.LEFT_WRIST], w, h)

        # Elbow angle: ~90° at the start (hands by the shoulders),
        # ~170° with the arm straight overhead. (It used to measure the
        # angle at the shoulder, which never reached 160°, so no rep counted.)
        angle = calc_angle(shoulder, elbow, wrist)
        self.angle = angle

        if angle < 100:
            self.stage = "down"
        if angle > 160 and self.stage == "down":
            self.stage = "up"
            self.reps += 1

        if self.stage == "up":
            self.feedback = "Lock out at top, then lower slowly"
            self.feedback_color = COLOR_ACCENT2
            self.posture_ok = True
        else:
            self.feedback = "Press up with control"
            self.feedback_color = COLOR_ACCENT
            self.posture_ok = True


# ------------------------------------------------------------------ #
#  Gym Module Screen                                                    #
# ------------------------------------------------------------------ #
class GymPostureModule:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.tracker = PoseTracker()
        self.back_btn = BackButton()
        self.state = "select"     # select → workout → rest → done
        self.selected_exercise = None
        self.counter = None
        self.session_start = None
        self.rest_start = None
        self.rest_duration = 30   # seconds
        self.sets_done = 0
        self.total_sets = 3
        self.session_log = []

        # Exercise select buttons
        self._build_select_buttons()

    def _build_select_buttons(self):
        self.ex_buttons = {}
        keys = list(EXERCISES.keys())
        cols = 2
        btn_w, btn_h = 380, 140
        start_x = (SCREEN_WIDTH - (btn_w * cols + 40)) // 2
        start_y = 180
        for i, key in enumerate(keys):
            col = i % cols
            row = i // cols
            x = start_x + col * (btn_w + 40)
            y = start_y + row * (btn_h + 28)
            ex = EXERCISES[key]
            self.ex_buttons[key] = {
                'rect': pygame.Rect(x, y, btn_w, btn_h),
                'color': ex['color'],
                'label': ex['label'],
                'icon': ex['icon'],
            }

    def update(self, frame, cursor_x, cursor_y, click_fired, go_back):
        if go_back:
            if self.state == "workout":
                self._end_set()
                self.state = "select"
                return None
            self.release()
            return "back"

        if self.back_btn.is_hovered(cursor_x, cursor_y) and click_fired:
            self.release()
            return "back"

        if self.state == "select":
            if click_fired:
                for key, btn in self.ex_buttons.items():
                    if btn['rect'].collidepoint(cursor_x, cursor_y):
                        self._start_exercise(key)
                        break

        elif self.state == "workout":
            results = self.tracker.process(frame)
            if results.pose_landmarks:
                h, w = frame.shape[:2]
                self.counter.update(results.pose_landmarks, w, h)

            # Draw skeleton on frame (we'll blit it later in draw)
            self._last_results = results
            self._last_frame = self.tracker.draw_landmarks(frame.copy(), results)

            # Auto-end set at target reps
            target = EXERCISES[self.selected_exercise]['target_reps']
            if self.counter.reps >= target:
                self._end_set()

        elif self.state == "rest":
            elapsed = time.time() - self.rest_start
            if elapsed >= self.rest_duration or click_fired:
                if self.sets_done < self.total_sets:
                    self._start_exercise(self.selected_exercise)
                else:
                    self.state = "done"

        return None

    def _start_exercise(self, key):
        self.selected_exercise = key
        self.counter = ExerciseCounter(key)
        self.session_start = time.time()
        self.state = "workout"
        self._last_results = None
        self._last_frame = None

    def _end_set(self):
        self.sets_done += 1
        duration = int(time.time() - self.session_start)
        self.session_log.append({
            "exercise": self.selected_exercise,
            "reps": self.counter.reps,
            "duration_s": duration,
            "set": self.sets_done,
        })
        if self.sets_done >= self.total_sets:
            self.state = "done"
            add_gym_session(self.profile, {
                "exercise": self.selected_exercise,
                "sets": self.total_sets,
                "log": self.session_log,
            })
        else:
            self.rest_start = time.time()
            self.state = "rest"

    def draw(self, frame, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cursor_x, cursor_y))

        if self.state == "select":
            self._draw_select(cursor_x, cursor_y)
        elif self.state == "workout":
            self._draw_workout(cursor_x, cursor_y)
        elif self.state == "rest":
            self._draw_rest(cursor_x, cursor_y)
        elif self.state == "done":
            self._draw_done(cursor_x, cursor_y)

    def _draw_select(self, cx, cy):
        draw_text(self.screen, "Choose Your Exercise", SCREEN_WIDTH // 2, 100,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, "Point and click to select",
                  SCREEN_WIDTH // 2, 150, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        for key, btn in self.ex_buttons.items():
            hovered = btn['rect'].collidepoint(cx, cy)
            ex = EXERCISES[key]

            scale = 1.04 if hovered else 1.0
            w = int(btn['rect'].w * scale)
            h = int(btn['rect'].h * scale)
            x = btn['rect'].x - (w - btn['rect'].w) // 2
            y = btn['rect'].y - (h - btn['rect'].h) // 2

            draw_shadow(self.screen, (x, y, w, h), CORNER_RADIUS)
            bg = tuple(min(255, v + 20) for v in btn['color']) if hovered else (255, 255, 255)
            draw_rounded_rect(self.screen, bg, (x, y, w, h), CORNER_RADIUS)

            # Color accent bar on left
            draw_rounded_rect(self.screen, btn['color'], (x, y, 8, h), 4)

            # Icon
            draw_text(self.screen, ex['icon'], x + 30, y + 30,
                      size=FONT_LARGE, color=btn['color'], bold=True)
            draw_text(self.screen, ex['label'], x + 30, y + 82,
                      size=FONT_MEDIUM, bold=True)
            draw_text(self.screen, f"Target: {ex['target_reps']} reps × 3 sets",
                      x + 30, y + 115, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)

    def _draw_workout(self, cx, cy):
        if not self.selected_exercise or not self.counter:
            return

        ex = EXERCISES[self.selected_exercise]
        prev_w, prev_h = 580, 480
        prev_x = 60
        prev_y = 90

        # Camera with skeleton
        if self._last_frame is not None:
            frame_rgb = cv2.cvtColor(self._last_frame, cv2.COLOR_BGR2RGB)
            frame_resized = cv2.resize(frame_rgb, (prev_w, prev_h))
            surf = pygame.surfarray.make_surface(np.rot90(frame_resized))
            draw_shadow(self.screen, (prev_x, prev_y, prev_w, prev_h), 12)
            self.screen.blit(surf, (prev_x, prev_y))

        # Posture feedback overlay on frame
        fb_color = self.counter.feedback_color
        feedback_surf = pygame.Surface((prev_w, 54), pygame.SRCALPHA)
        feedback_surf.fill((*fb_color, 210))
        self.screen.blit(feedback_surf, (prev_x, prev_y + prev_h - 54))
        draw_text(self.screen, self.counter.feedback,
                  prev_x + prev_w // 2, prev_y + prev_h - 42,
                  size=FONT_TINY, color=(255, 255, 255), bold=True, center=True)

        # Right panel
        rx = prev_x + prev_w + 60
        ry = 90

        draw_text(self.screen, ex['label'], rx, ry, size=FONT_LARGE, bold=True)
        draw_text(self.screen, f"Set {self.sets_done + 1} of {self.total_sets}",
                  rx, ry + 62, size=FONT_SMALL, color=COLOR_TEXT_SECONDARY)

        # Rep counter — big number
        rep_y = ry + 120
        draw_text(self.screen, str(self.counter.reps),
                  rx + 80, rep_y, size=96, bold=True, color=ex['color'], center=True)
        draw_text(self.screen, "reps", rx + 80, rep_y + 100,
                  size=FONT_SMALL, color=COLOR_TEXT_SECONDARY, center=True)

        # Progress to target
        target = ex['target_reps']
        bar_y = rep_y + 150
        draw_progress_bar(self.screen, rx, bar_y, 400, 10,
                          self.counter.reps, target, color=ex['color'])
        draw_text(self.screen, f"{self.counter.reps} / {target} reps",
                  rx, bar_y + 18, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

        # Joint angle
        draw_text(self.screen, f"Joint angle: {self.counter.angle:.0f}°",
                  rx, bar_y + 58, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

        # Tip of the moment
        tip_y = bar_y + 110
        draw_rounded_rect(self.screen, (240, 247, 255), (rx, tip_y, 400, 80), 12)
        draw_text(self.screen, "💡 Tip", rx + 16, tip_y + 10,
                  size=FONT_TINY, bold=True, color=COLOR_ACCENT)
        draw_text_wrapped(self.screen, self.counter.current_tip(),
                          rx + 16, tip_y + 36, 368, size=FONT_TINY,
                          color=COLOR_TEXT_PRIMARY)

        # Session timer
        elapsed = int(time.time() - self.session_start)
        m, s = divmod(elapsed, 60)
        draw_text(self.screen, f"⏱  {m:02d}:{s:02d}", rx, tip_y + 110,
                  size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

    def _draw_rest(self, cx, cy):
        elapsed = time.time() - self.rest_start
        remaining = max(0, self.rest_duration - elapsed)
        progress = elapsed / self.rest_duration

        cx_s = SCREEN_WIDTH // 2
        cy_s = SCREEN_HEIGHT // 2

        draw_text(self.screen, "Rest Time", cx_s, 120,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, f"Set {self.sets_done} complete!",
                  cx_s, 180, size=FONT_MEDIUM, color=COLOR_ACCENT2, center=True)

        # Big countdown
        draw_text(self.screen, f"{int(remaining)}s",
                  cx_s, cy_s - 60, size=96, bold=True,
                  color=COLOR_ACCENT, center=True)
        draw_text(self.screen, "until next set",
                  cx_s, cy_s + 50, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        draw_progress_bar(self.screen, cx_s - 200, cy_s + 110, 400, 8,
                          progress, 1.0, color=COLOR_ACCENT2)

        draw_text(self.screen, "Tap anywhere to skip rest",
                  cx_s, cy_s + 160, size=FONT_TINY,
                  color=COLOR_TEXT_SECONDARY, center=True)

        # Tips during rest
        tips = [
            "Stay hydrated — drink water now!",
            "Shake out your arms and legs",
            "Take 3-4 deep breaths",
            "Keep your heart rate steady",
        ]
        tip = tips[int(elapsed) % len(tips)]
        draw_rounded_rect(self.screen, (240, 252, 244),
                          (cx_s - 240, cy_s + 200, 480, 60), 12)
        draw_text(self.screen, f"💡 {tip}", cx_s, cy_s + 220,
                  size=FONT_TINY, color=(52, 120, 70), center=True)

    def _draw_done(self, cx, cy):
        cx_s = SCREEN_WIDTH // 2

        draw_text(self.screen, "Workout Complete! 🎉",
                  cx_s, 140, size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, "Great job — here's your summary",
                  cx_s, 200, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        total_reps = sum(s['reps'] for s in self.session_log)
        total_time = sum(s['duration_s'] for s in self.session_log)
        m, s = divmod(total_time, 60)

        stats = [
            ("Total Reps", str(total_reps), COLOR_ACCENT),
            ("Sets Completed", str(self.sets_done), COLOR_ACCENT2),
            ("Duration", f"{m}m {s}s", (175, 82, 222)),
        ]

        stat_x = cx_s - 380
        for i, (label, val, color) in enumerate(stats):
            x = stat_x + i * 260
            draw_shadow(self.screen, (x, 280, 220, 120), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255, 255, 255), (x, 280, 220, 120), CORNER_RADIUS)
            draw_text(self.screen, val, x + 110, 300,
                      size=FONT_LARGE, bold=True, color=color, center=True)
            draw_text(self.screen, label, x + 110, 360,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)

        # Set breakdown
        draw_text(self.screen, "Set Breakdown", cx_s, 440,
                  size=FONT_MEDIUM, bold=True, center=True)
        for i, log in enumerate(self.session_log):
            ex_name = EXERCISES[log['exercise']]['label']
            m2, s2 = divmod(log['duration_s'], 60)
            line = f"Set {log['set']}:  {log['reps']} reps  ·  {m2}m {s2}s"
            draw_text(self.screen, line, cx_s, 490 + i * 36,
                      size=FONT_SMALL, color=COLOR_TEXT_PRIMARY, center=True)

        draw_text(self.screen, "Use fist gesture or back button to return",
                  cx_s, SCREEN_HEIGHT - 80, size=FONT_TINY,
                  color=COLOR_TEXT_SECONDARY, center=True)

    def release(self):
        self.tracker.release()
