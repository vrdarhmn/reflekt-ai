# modules/dashboard.py — Progress Tracker & Personal Dashboard
# Shows user history: skin scans, gym sessions, diet plans, streaks

import pygame
import time
import math
from datetime import datetime, timedelta
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_progress_bar, draw_pill, BackButton,
                      draw_status_bar, draw_shadow, get_font)


TABS = ["Overview", "Skin", "Gym", "Diet"]


class DashboardModule:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.back_btn = BackButton()
        self.active_tab = 0

        tab_total_w = len(TABS) * 180 + (len(TABS)-1)*12
        tab_x = (SCREEN_WIDTH - tab_total_w) // 2
        self.tab_rects = [
            pygame.Rect(tab_x + i * 192, 100, 180, 48)
            for i in range(len(TABS))
        ]

    def update(self, frame, cursor_x, cursor_y, click_fired, go_back):
        if go_back or (self.back_btn.is_hovered(cursor_x, cursor_y) and click_fired):
            return "back"
        if click_fired:
            for i, rect in enumerate(self.tab_rects):
                if rect.collidepoint(cursor_x, cursor_y):
                    self.active_tab = i
        return None

    def draw(self, frame, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cursor_x, cursor_y))

        # Tab bar
        for i, (tab, rect) in enumerate(zip(TABS, self.tab_rects)):
            active = self.active_tab == i
            hovered = rect.collidepoint(cursor_x, cursor_y)
            bg = COLOR_ACCENT if active else ((235, 235, 240) if not hovered else (225, 225, 232))
            draw_shadow(self.screen, rect, 12)
            draw_rounded_rect(self.screen, bg, rect, 12)
            tc = (255, 255, 255) if active else COLOR_TEXT_PRIMARY
            draw_text(self.screen, tab, rect.centerx, rect.y + 12,
                      size=FONT_SMALL, bold=active, color=tc, center=True)

        # Tab content
        if self.active_tab == 0:
            self._draw_overview()
        elif self.active_tab == 1:
            self._draw_skin()
        elif self.active_tab == 2:
            self._draw_gym()
        elif self.active_tab == 3:
            self._draw_diet()

    # ---------------------------------------------------------------- #
    def _draw_overview(self):
        p = self.profile
        s = p['stats']
        y0 = 180

        draw_text(self.screen, f"Welcome back, {p['name']} 👋",
                  SCREEN_WIDTH // 2, y0, size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen,
                  f"Member since {p['created_at'][:10]}",
                  SCREEN_WIDTH // 2, y0 + 58, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        # Stat cards row
        stats_data = [
            ("Total Sessions", str(s['total_sessions']),        COLOR_ACCENT),
            ("Skin Scans",     str(s['skin_scans']),            (255, 149, 0)),
            ("Gym Sessions",   str(s['gym_sessions']),          COLOR_ACCENT2),
            ("Diet Plans",     str(s['diet_plans_generated']), (175, 82, 222)),
        ]
        card_w, card_h = 220, 110
        total_cw = len(stats_data) * card_w + (len(stats_data)-1)*20
        sx = (SCREEN_WIDTH - total_cw) // 2
        sy = y0 + 120
        for i, (label, val, color) in enumerate(stats_data):
            x = sx + i * (card_w + 20)
            draw_shadow(self.screen, (x, sy, card_w, card_h), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255,255,255), (x, sy, card_w, card_h), CORNER_RADIUS)
            draw_rounded_rect(self.screen, color, (x, sy, card_w, 5), 3)
            draw_text(self.screen, val, x + card_w//2, sy + 18,
                      size=FONT_LARGE, bold=True, color=color, center=True)
            draw_text(self.screen, label, x + card_w//2, sy + 72,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)

        # Body stats
        body_y = sy + card_h + 40
        draw_text(self.screen, "Your Profile", 80, body_y,
                  size=FONT_MEDIUM, bold=True)
        fields = [
            ("Age",    str(p.get('age') or '—') + (" yrs" if p.get('age') else '')),
            ("Height", str(p.get('height_cm') or '—') + (" cm" if p.get('height_cm') else '')),
            ("Weight", str(p.get('weight_kg') or '—') + (" kg" if p.get('weight_kg') else '')),
            ("Gender", str(p.get('gender') or '—').capitalize()),
        ]
        for i, (label, val) in enumerate(fields):
            x = 80 + i * 240
            draw_shadow(self.screen, (x, body_y + 48, 210, 80), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255,255,255), (x, body_y+48, 210, 80), CORNER_RADIUS)
            draw_text(self.screen, label, x+16, body_y+58,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, val, x+16, body_y+82, size=FONT_MEDIUM, bold=True)

        # BMI if stats available
        if p.get('height_cm') and p.get('weight_kg'):
            h = float(p['height_cm']) / 100
            bmi = float(p['weight_kg']) / (h * h)
            if bmi < 18.5:   cat, bmi_color = "Underweight", (0,122,255)
            elif bmi < 25.0: cat, bmi_color = "Normal",      COLOR_ACCENT2
            elif bmi < 30.0: cat, bmi_color = "Overweight",  (255,149,0)
            else:            cat, bmi_color = "Obese",        COLOR_ACCENT3

            bx = 80 + 4 * 240
            draw_shadow(self.screen, (bx, body_y+48, 210, 80), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255,255,255), (bx, body_y+48, 210, 80), CORNER_RADIUS)
            draw_text(self.screen, "BMI", bx+16, body_y+58,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, f"{bmi:.1f}", bx+16, body_y+78,
                      size=FONT_MEDIUM, bold=True, color=bmi_color)
            draw_text(self.screen, cat, bx+16, body_y+110,
                      size=FONT_TINY, color=bmi_color)

        # Recent activity
        recent_y = body_y + 160
        draw_text(self.screen, "Recent Activity", 80, recent_y,
                  size=FONT_MEDIUM, bold=True)
        recent = self._get_recent_activity()
        if not recent:
            draw_text(self.screen, "No activity yet — start a module!",
                      80, recent_y+44, size=FONT_SMALL, color=COLOR_TEXT_SECONDARY)
        for i, item in enumerate(recent[:5]):
            iy = recent_y + 44 + i*44
            dot_color = item.get('color', COLOR_ACCENT)
            pygame.draw.circle(self.screen, dot_color, (96, iy+12), 8)
            draw_text(self.screen, item['text'], 116, iy,
                      size=FONT_SMALL, color=COLOR_TEXT_PRIMARY)
            draw_text(self.screen, item['time'], SCREEN_WIDTH-200, iy,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

    def _get_recent_activity(self):
        items = []
        p = self.profile
        for s in p.get('skin_sessions', [])[-3:]:
            items.append({
                'text': f"Skin scan — {s.get('skin_type','?')} skin, {s.get('acne_level','?')} acne",
                'time': s.get('timestamp','')[:10],
                'color': (255,149,0),
            })
        for g in p.get('gym_sessions', [])[-3:]:
            items.append({
                'text': f"Gym — {g.get('exercise','?').replace('_',' ').title()}, {g.get('sets',0)} sets",
                'time': g.get('timestamp','')[:10],
                'color': COLOR_ACCENT2,
            })
        for d in p.get('diet_plans', [])[-2:]:
            items.append({
                'text': f"Diet plan — {d.get('goal','?').replace('_',' ').title()}",
                'time': d.get('timestamp','')[:10],
                'color': (175,82,222),
            })
        items.sort(key=lambda x: x['time'], reverse=True)
        return items[:5]

    # ---------------------------------------------------------------- #
    def _draw_skin(self):
        sessions = self.profile.get('skin_sessions', [])
        self._draw_section_header("Skin Analysis History", len(sessions), "scans")

        if not sessions:
            self._draw_empty("No skin scans yet.\nGo to Skin Analysis to get started.")
            return

        latest = sessions[-1]
        ly = 200
        # Latest result card
        draw_shadow(self.screen, (80, ly, 500, 200), CORNER_RADIUS)
        draw_rounded_rect(self.screen, (255,255,255), (80, ly, 500, 200), CORNER_RADIUS)
        draw_text(self.screen, "Latest Scan", 104, ly+16, size=FONT_TINY,
                  color=COLOR_TEXT_SECONDARY, bold=True)
        draw_text(self.screen, latest.get('skin_type','—'), 104, ly+44,
                  size=FONT_LARGE, bold=True, color=COLOR_ACCENT)
        items = [
            ("Acne",     latest.get('acne_level','—')),
            ("Oiliness", f"{latest.get('oiliness',0)}%"),
            ("Tone",     f"{latest.get('tone_evenness',0)}%"),
        ]
        for i, (k, v) in enumerate(items):
            draw_text(self.screen, k, 104+i*155, ly+110, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, v, 104+i*155, ly+132, size=FONT_MEDIUM, bold=True)
        draw_text(self.screen, latest.get('timestamp','')[:16].replace('T',' '),
                  104, ly+172, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

        # History list
        draw_text(self.screen, "All Scans", 80, ly+220, size=FONT_MEDIUM, bold=True)
        for i, s in enumerate(reversed(sessions[-8:])):
            iy = ly + 264 + i*52
            draw_shadow(self.screen, (80, iy, SCREEN_WIDTH-160, 44), 8)
            draw_rounded_rect(self.screen, (255,255,255), (80, iy, SCREEN_WIDTH-160, 44), 8)
            draw_text(self.screen, s.get('skin_type','—'), 104, iy+10,
                      size=FONT_SMALL, bold=True, color=COLOR_ACCENT)
            draw_text(self.screen, f"Acne: {s.get('acne_level','—')}  ·  Oiliness: {s.get('oiliness',0)}%  ·  Tone: {s.get('tone_evenness',0)}%",
                      300, iy+12, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, s.get('timestamp','')[:10],
                      SCREEN_WIDTH-220, iy+12, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)

    # ---------------------------------------------------------------- #
    def _draw_gym(self):
        sessions = self.profile.get('gym_sessions', [])
        self._draw_section_header("Gym Session History", len(sessions), "sessions")

        if not sessions:
            self._draw_empty("No gym sessions yet.\nGo to Gym & Posture to get started.")
            return

        # Totals
        total_sets = sum(s.get('sets',0) for s in sessions)
        total_reps = sum(
            sum(l.get('reps',0) for l in s.get('log',[]))
            for s in sessions
        )

        cards = [
            ("Sessions", str(len(sessions)), COLOR_ACCENT),
            ("Total Sets", str(total_sets), COLOR_ACCENT2),
            ("Total Reps", str(total_reps), (255,149,0)),
        ]
        cx_start = 80
        for i, (label, val, color) in enumerate(cards):
            x = cx_start + i*280
            draw_shadow(self.screen, (x, 200, 240, 100), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255,255,255), (x, 200, 240, 100), CORNER_RADIUS)
            draw_rounded_rect(self.screen, color, (x, 200, 240, 5), 3)
            draw_text(self.screen, val, x+120, 218, size=FONT_LARGE,
                      bold=True, color=color, center=True)
            draw_text(self.screen, label, x+120, 270, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY, center=True)

        # Session history
        draw_text(self.screen, "Recent Sessions", 80, 328, size=FONT_MEDIUM, bold=True)
        for i, s in enumerate(reversed(sessions[-7:])):
            iy = 372 + i * 56
            ex_name = s.get('exercise','?').replace('_',' ').title()
            draw_shadow(self.screen, (80, iy, SCREEN_WIDTH-160, 46), 8)
            draw_rounded_rect(self.screen, (255,255,255), (80, iy, SCREEN_WIDTH-160, 46), 8)
            draw_pill(self.screen, ex_name, 96, iy+10, color=COLOR_ACCENT2)
            set_reps = sum(l.get('reps',0) for l in s.get('log',[]))
            draw_text(self.screen, f"{s.get('sets',0)} sets  ·  {set_reps} reps",
                      340, iy+14, size=FONT_SMALL, color=COLOR_TEXT_PRIMARY)
            draw_text(self.screen, s.get('timestamp','')[:10],
                      SCREEN_WIDTH-200, iy+14, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)

    # ---------------------------------------------------------------- #
    def _draw_diet(self):
        plans = self.profile.get('diet_plans', [])
        self._draw_section_header("Diet Plan History", len(plans), "plans generated")

        if not plans:
            self._draw_empty("No diet plans yet.\nGo to Diet Plan to generate one.")
            return

        # Goal breakdown chart (simple bar)
        goal_counts = {}
        for d in plans:
            g = d.get('goal','?')
            goal_counts[g] = goal_counts.get(g, 0) + 1

        draw_text(self.screen, "Goals Breakdown", 80, 200, size=FONT_MEDIUM, bold=True)
        goal_colors = {
            'weight_loss': COLOR_ACCENT3,
            'maintenance': COLOR_ACCENT,
            'muscle_gain': COLOR_ACCENT2,
        }
        goal_labels = {
            'weight_loss': 'Weight Loss',
            'maintenance': 'Maintenance',
            'muscle_gain': 'Muscle Gain',
        }
        max_count = max(goal_counts.values()) if goal_counts else 1
        for i, (goal, count) in enumerate(goal_counts.items()):
            bx = 80 + i*300
            color = goal_colors.get(goal, COLOR_ACCENT)
            label = goal_labels.get(goal, goal)
            draw_rounded_rect(self.screen, (255,255,255), (bx, 240, 260, 80), CORNER_RADIUS)
            draw_progress_bar(self.screen, bx+16, 268, 228, 16,
                              count, max_count, color=color)
            draw_text(self.screen, label, bx+16, 248, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, f"×{count}", bx+200, 248, size=FONT_TINY,
                      bold=True, color=color)

        # Plan history
        draw_text(self.screen, "Recent Plans", 80, 360, size=FONT_MEDIUM, bold=True)
        for i, d in enumerate(reversed(plans[-8:])):
            iy = 400 + i*54
            draw_shadow(self.screen, (80, iy, SCREEN_WIDTH-160, 44), 8)
            draw_rounded_rect(self.screen, (255,255,255), (80, iy, SCREEN_WIDTH-160, 44), 8)
            goal = d.get('goal','?')
            label = goal_labels.get(goal, goal)
            color = goal_colors.get(goal, COLOR_ACCENT)
            draw_pill(self.screen, label, 96, iy+10, color=color)
            t = d.get('totals', {})
            draw_text(self.screen,
                      f"{t.get('calories','?')} kcal  ·  P:{t.get('protein','?')}g  C:{t.get('carbs','?')}g  F:{t.get('fat','?')}g",
                      320, iy+13, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, d.get('timestamp','')[:10],
                      SCREEN_WIDTH-200, iy+13, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY)

    # ---------------------------------------------------------------- #
    def _draw_section_header(self, title, count, unit):
        draw_text(self.screen, title, SCREEN_WIDTH//2, 164,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, f"{count} {unit} recorded",
                  SCREEN_WIDTH//2, 164+54, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

    def _draw_empty(self, msg):
        draw_text_wrapped(self.screen, msg, SCREEN_WIDTH//2-200, 300,
                          400, size=FONT_MEDIUM, color=COLOR_TEXT_SECONDARY)

    def release(self):
        pass
