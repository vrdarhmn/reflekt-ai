# modules/skin_analysis.py — Skin analysis: skin type + pimple/blemish detection
# Uses OpenCV + color analysis (no heavy ML model needed — works great on Pi 5)
# MediaPipe face mesh is used for face landmark detection

import cv2
import numpy as np
import mediapipe as mp
import pygame
import time
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_progress_bar, draw_pill, BackButton,
                      draw_status_bar, draw_shadow, Card, get_font)
from core.profiles import add_skin_session


# ------------------------------------------------------------------ #
#  Skin Analysis Engine                                                 #
# ------------------------------------------------------------------ #
class SkinAnalyzer:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
            refine_landmarks=True
        )

    def analyze(self, frame):
        """
        Analyze a BGR frame.
        Returns dict with: skin_type, oiliness, pimple_count, pimple_locations,
                           brightness, tone_evenness, recommendations
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)

        if not results.multi_face_landmarks:
            return None

        h, w = frame.shape[:2]
        landmarks = results.multi_face_landmarks[0].landmark

        # ---- Extract face region ----
        face_pts = np.array([[int(l.x * w), int(l.y * h)] for l in landmarks])
        x1, y1 = face_pts.min(axis=0)
        x2, y2 = face_pts.max(axis=0)

        # Add margin
        margin = 20
        x1 = max(0, x1 - margin)
        y1 = max(0, y1 - margin)
        x2 = min(w, x2 + margin)
        y2 = min(h, y2 + margin)

        face_roi = frame[y1:y2, x1:x2]
        if face_roi.size == 0:
            return None

        # ---- Where the skin actually is ----
        # Only the inside of the face outline, minus eyes, eyebrows and lips.
        # (Measuring the whole box around the face counted hair, eyebrows,
        # teeth and background as "blemishes" and "oil".)
        area_mask = self._face_skin_mask(face_pts, x1, y1, face_roi.shape[:2])

        # ---- Skin type detection ----
        # Convert to HSV for better analysis
        hsv = cv2.cvtColor(face_roi, cv2.COLOR_BGR2HSV)
        # Create skin mask
        lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        upper_skin = np.array([20, 150, 255], dtype=np.uint8)
        skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)
        skin_mask = cv2.bitwise_and(skin_mask, area_mask)
        if cv2.countNonZero(skin_mask) < 0.2 * cv2.countNonZero(area_mask):
            # unusual lighting or skin tone outside the colour range:
            # fall back to the face area itself
            skin_mask = area_mask

        # Mean values in skin region
        mean_val = cv2.mean(face_roi, mask=skin_mask)
        brightness = int(np.mean([mean_val[0], mean_val[1], mean_val[2]]))

        # Oiliness estimation via variance in L channel
        lab = cv2.cvtColor(face_roi, cv2.COLOR_BGR2LAB)
        l_channel = lab[:, :, 0]
        oiliness_score = float(np.std(l_channel[skin_mask > 0]))

        # Normalize oiliness to 0-100
        oiliness = min(100, int(oiliness_score * 2))

        # Skin type classification
        if oiliness > 60:
            skin_type = "Oily"
            skin_desc = "Your skin produces excess sebum. T-zone tends to shine."
        elif oiliness > 35:
            skin_type = "Combination"
            skin_desc = "Oily in the T-zone (forehead, nose, chin) but normal or dry elsewhere."
        elif brightness < 90:
            skin_type = "Dry"
            skin_desc = "Your skin lacks moisture. May feel tight or flaky."
        else:
            skin_type = "Normal"
            skin_desc = "Well-balanced skin with minimal issues."

        # ---- Pimple / blemish detection ----
        # Convert to grayscale and look for dark spots and red areas
        gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (9, 9), 2)

        # Detect spots using blob detection
        params = cv2.SimpleBlobDetector_Params()
        params.filterByArea = True
        params.minArea = 15
        params.maxArea = 800
        params.filterByCircularity = True
        params.minCircularity = 0.4
        params.filterByConvexity = False
        params.filterByInertia = False

        # Find dark blobs (pores, blackheads)
        inv = cv2.bitwise_not(blur)
        detector = cv2.SimpleBlobDetector_create(params)
        dark_keypoints = [k for k in detector.detect(inv)
                          if self._inside(skin_mask, k.pt)]

        # Find red areas (inflamed pimples)
        b, g, r = cv2.split(face_roi)
        red_mask = cv2.subtract(r.astype(np.int16), g.astype(np.int16))
        red_mask = np.clip(red_mask, 0, 255).astype(np.uint8)
        _, red_thresh = cv2.threshold(red_mask, 30, 255, cv2.THRESH_BINARY)
        red_thresh = cv2.morphologyEx(red_thresh, cv2.MORPH_OPEN,
                                       np.ones((5, 5), np.uint8))
        contours, _ = cv2.findContours(red_thresh, cv2.RETR_EXTERNAL,
                                        cv2.CHAIN_APPROX_SIMPLE)
        red_spots = [c for c in contours if 30 < cv2.contourArea(c) < 1500
                     and self._inside(skin_mask, self._centre(c))]

        pimple_count = len(dark_keypoints) + len(red_spots)
        pimple_count = min(pimple_count, 30)  # cap display

        # Pimple severity
        if pimple_count < 3:
            acne_level = "Clear"
            acne_color = (52, 199, 89)
        elif pimple_count < 8:
            acne_level = "Mild"
            acne_color = (255, 204, 0)
        elif pimple_count < 15:
            acne_level = "Moderate"
            acne_color = (255, 149, 0)
        else:
            acne_level = "Severe"
            acne_color = (255, 59, 48)

        # Tone evenness
        tone_std = float(np.std(gray[skin_mask > 0])) if skin_mask.sum() > 0 else 50.0
        tone_evenness = max(0, 100 - int(tone_std))

        # ---- Recommendations ----
        recs = _get_recommendations(skin_type, acne_level, tone_evenness, oiliness)

        # Store pimple locations relative to full frame for overlay
        spot_locations = []
        for kp in dark_keypoints[:10]:
            spot_locations.append((int(kp.pt[0] + x1), int(kp.pt[1] + y1), 'dark'))
        for c in red_spots[:10]:
            M = cv2.moments(c)
            if M['m00'] > 0:
                cx_ = int(M['m10'] / M['m00']) + x1
                cy_ = int(M['m01'] / M['m00']) + y1
                spot_locations.append((cx_, cy_, 'red'))

        return {
            "skin_type": skin_type,
            "skin_desc": skin_desc,
            "oiliness": oiliness,
            "brightness": brightness,
            "acne_level": acne_level,
            "acne_color": acne_color,
            "pimple_count": pimple_count,
            "tone_evenness": tone_evenness,
            "recommendations": recs,
            "spot_locations": spot_locations,
            "face_box": (x1, y1, x2 - x1, y2 - y1),
        }

    @staticmethod
    def _inside(mask, pt):
        x, y = int(pt[0]), int(pt[1])
        return 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] and mask[y, x] > 0

    @staticmethod
    def _centre(contour):
        m = cv2.moments(contour)
        if m['m00'] == 0:
            return (-1, -1)
        return (m['m10'] / m['m00'], m['m01'] / m['m00'])

    def _face_skin_mask(self, face_pts, x1, y1, shape):
        """Mask of the face skin: face outline minus eyes, eyebrows and lips."""
        fm = self.mp_face_mesh
        mask = np.zeros(shape, np.uint8)
        pts = face_pts - np.array([x1, y1])

        def region(connections):
            idx = sorted({i for pair in connections for i in pair})
            return cv2.convexHull(pts[idx].astype(np.int32))

        cv2.fillConvexPoly(mask, region(fm.FACEMESH_FACE_OVAL), 255)
        for part in (fm.FACEMESH_LEFT_EYE, fm.FACEMESH_RIGHT_EYE,
                     fm.FACEMESH_LEFT_EYEBROW, fm.FACEMESH_RIGHT_EYEBROW,
                     fm.FACEMESH_LIPS):
            cv2.fillConvexPoly(mask, region(part), 0)
        # keep a little away from the hairline, jaw edge and the cut-outs
        size = max(3, int(min(shape) * 0.04)) | 1
        return cv2.erode(mask, np.ones((size, size), np.uint8))

    def release(self):
        self.face_mesh.close()


def _get_recommendations(skin_type, acne_level, tone_evenness, oiliness):
    recs = []
    if skin_type == "Oily":
        recs += ["Use a gentle foaming cleanser twice daily",
                 "Apply oil-free, non-comedogenic moisturizer",
                 "Use salicylic acid toner to control oil"]
    elif skin_type == "Dry":
        recs += ["Use a creamy hydrating cleanser",
                 "Apply thick moisturizer with hyaluronic acid",
                 "Avoid hot water when washing face"]
    elif skin_type == "Combination":
        recs += ["Use a balanced pH cleanser",
                 "Apply lighter moisturizer on T-zone",
                 "Use clay mask on oily areas weekly"]
    else:
        recs += ["Maintain your routine with gentle cleanser",
                 "Use SPF 30+ sunscreen daily"]

    if acne_level in ("Moderate", "Severe"):
        recs += ["Apply benzoyl peroxide spot treatment",
                 "Consider seeing a dermatologist"]
    elif acne_level == "Mild":
        recs.append("Try niacinamide serum for blemish reduction")

    if tone_evenness < 60:
        recs.append("Use vitamin C serum for even skin tone")

    return recs[:5]


# ------------------------------------------------------------------ #
#  Skin Analysis Screen                                                 #
# ------------------------------------------------------------------ #
class SkinAnalysisModule:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.analyzer = SkinAnalyzer()
        self.back_btn = BackButton()
        self.state = "scanning"   # scanning → results
        self.result = None
        self.scan_frames = 0
        self.SCAN_FRAMES_NEEDED = 45   # ~1.5 sec at 30fps
        self.progress = 0.0
        self._scan_start = time.time()

    def update(self, frame, cursor_x, cursor_y, click_fired, go_back):
        """
        Update module state. Returns "back" if user wants to exit.
        frame: BGR numpy array from camera
        """
        if go_back or self.back_btn.is_hovered(cursor_x, cursor_y) and click_fired:
            self.release()
            return "back"

        if self.state == "scanning":
            self.scan_frames += 1
            self.progress = min(1.0, self.scan_frames / self.SCAN_FRAMES_NEEDED)

            if self.scan_frames >= self.SCAN_FRAMES_NEEDED:
                result = self.analyzer.analyze(frame)
                if result:
                    self.result = result
                    self.result_frame = frame.copy()
                    self.state = "results"
                    add_skin_session(self.profile, {
                        "skin_type": result['skin_type'],
                        "acne_level": result['acne_level'],
                        "pimple_count": result['pimple_count'],
                        "oiliness": result['oiliness'],
                        "tone_evenness": result['tone_evenness'],
                    })
                else:
                    # Retry
                    self.scan_frames = self.SCAN_FRAMES_NEEDED - 10

        elif self.state == "results":
            # Rescan button area
            pass

        return None

    def draw(self, frame, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cursor_x, cursor_y))

        if self.state == "scanning":
            self._draw_scanning(frame, cursor_x, cursor_y)
        else:
            self._draw_results(frame, cursor_x, cursor_y)

    def _draw_scanning(self, frame, cx, cy):
        # Camera preview on left
        preview_w, preview_h = 560, 420
        preview_x = 80
        preview_y = (SCREEN_HEIGHT - preview_h) // 2

        # Convert frame to pygame surface
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_rgb = cv2.resize(frame_rgb, (preview_w, preview_h))
        frame_surf = pygame.surfarray.make_surface(np.rot90(frame_rgb))
        draw_shadow(self.screen, (preview_x, preview_y, preview_w, preview_h), 12)
        self.screen.blit(frame_surf, (preview_x, preview_y))

        # Overlay scanning ring on face
        overlay = pygame.Surface((preview_w, preview_h), pygame.SRCALPHA)
        scan_cx, scan_cy = preview_w // 2, preview_h // 2
        ring_r = int(130 * self.progress) + 30
        pygame.draw.circle(overlay, (*COLOR_ACCENT, int(200 * self.progress)),
                           (scan_cx, scan_cy), ring_r, 3)
        self.screen.blit(overlay, (preview_x, preview_y))

        # Right panel
        panel_x = preview_x + preview_w + 60
        panel_y = preview_y

        draw_text(self.screen, "Skin Analysis", panel_x, panel_y,
                  size=FONT_LARGE, bold=True)
        draw_text(self.screen, "Hold still while we scan your skin",
                  panel_x, panel_y + 70, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY)

        # Progress bar
        bar_y = panel_y + 130
        draw_progress_bar(self.screen, panel_x, bar_y, 460, 8,
                          self.progress, 1.0)
        pct = int(self.progress * 100)
        draw_text(self.screen, f"Scanning... {pct}%", panel_x, bar_y + 24,
                  size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

        # What we're checking
        checks = ["Skin type (oily/dry/normal)", "Blemish detection",
                  "Tone evenness", "Brightness analysis"]
        for i, check in enumerate(checks):
            done = self.progress > (i + 1) / len(checks)
            icon = "✓" if done else "○"
            color = COLOR_ACCENT2 if done else COLOR_TEXT_SECONDARY
            draw_text(self.screen, f"{icon}  {check}", panel_x,
                      bar_y + 80 + i * 44, size=FONT_SMALL, color=color)

    def _draw_results(self, frame, cx, cy):
        r = self.result
        pad = 60
        col_w = (SCREEN_WIDTH - pad * 3) // 2

        # Left: the analysed photo with the spots marked on it
        left_x, left_y = pad, 100
        box_w, box_h = col_w, 380

        # Use the frame that was analysed, so the marks stay on the face even
        # if the person has moved since (the live frame no longer matches)
        shown = getattr(self, "result_frame", None)
        if shown is None:
            shown = frame
        frame_marked = cv2.cvtColor(shown, cv2.COLOR_BGR2RGB)

        # Spot positions are in the analysed frame's own pixels: mark them
        # before resizing (they used to be scaled twice and land off the face)
        for sx, sy, stype in r.get('spot_locations', [])[:15]:
            color = (255, 80, 80) if stype == 'red' else (80, 80, 255)
            cv2.circle(frame_marked, (int(sx), int(sy)), 7, color, 2)

        # Keep the photo's shape instead of stretching it into the box
        fh, fw = frame_marked.shape[:2]
        scale = min(box_w / fw, box_h / fh)
        prev_w, prev_h = int(fw * scale), int(fh * scale)
        img_x = left_x + (box_w - prev_w) // 2

        frame_resized = cv2.resize(frame_marked, (prev_w, prev_h))
        surf = pygame.surfarray.make_surface(np.rot90(frame_resized))
        draw_shadow(self.screen, (img_x, left_y, prev_w, prev_h), 12)
        self.screen.blit(surf, (img_x, left_y))

        # Skin type pill
        draw_pill(self.screen, r['skin_type'], left_x, left_y + prev_h + 16,
                  color=COLOR_ACCENT)
        draw_pill(self.screen, r['acne_level'], left_x + 120, left_y + prev_h + 16,
                  color=r['acne_color'])

        # Right: results panel
        right_x = pad * 2 + col_w
        right_y = 100

        draw_text(self.screen, "Your Skin Report", right_x, right_y,
                  size=FONT_LARGE, bold=True)

        # Metrics
        metrics = [
            ("Skin Type",     r['skin_type'],         COLOR_ACCENT),
            ("Oiliness",      f"{r['oiliness']}%",    (255, 149, 0)),
            ("Tone Evenness", f"{r['tone_evenness']}%",COLOR_ACCENT2),
            ("Blemishes",     f"{r['pimple_count']} spots", r['acne_color']),
        ]

        my = right_y + 70
        for label, val, color in metrics:
            draw_text(self.screen, label, right_x, my, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, val, right_x, my + 22, size=FONT_MEDIUM,
                      bold=True, color=color)
            my += 80

        # Skin description
        my += 10
        draw_text(self.screen, "About Your Skin", right_x, my,
                  size=FONT_SMALL, bold=True)
        my += 32
        h = draw_text_wrapped(self.screen, r['skin_desc'], right_x, my,
                               col_w - 20, size=FONT_TINY,
                               color=COLOR_TEXT_SECONDARY)
        my += h + 20

        # Recommendations
        draw_text(self.screen, "Recommendations", right_x, my,
                  size=FONT_SMALL, bold=True)
        my += 32
        for rec in r['recommendations'][:4]:
            draw_text(self.screen, f"• {rec}", right_x, my, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)
            my += 30

    def release(self):
        self.analyzer.release()
