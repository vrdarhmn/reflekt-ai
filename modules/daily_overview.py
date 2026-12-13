# modules/daily_overview.py — Daily Overview: clock, date, quote, tips
# No internet required — all local content

import pygame
import time
import math
import random
from datetime import datetime
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_shadow, BackButton, draw_status_bar, get_font)


QUOTES = [
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("Take care of your body. It's the only place you have to live.", "Jim Rohn"),
    ("Health is not about the weight you lose, but the life you gain.", "Unknown"),
    ("Your body can stand almost anything. It's your mind you have to convince.", "Unknown"),
    ("Motivation is what gets you started. Habit is what keeps you going.", "Jim Ryun"),
    ("The groundwork for all happiness is good health.", "Leigh Hunt"),
    ("Every day is a new beginning. Take a deep breath and start again.", "Unknown"),
    ("Believe you can and you're halfway there.", "Theodore Roosevelt"),
    ("Small steps every day lead to big changes over time.", "Unknown"),
    ("You don't have to be extreme, just consistent.", "Unknown"),
]

MORNING_TIPS = [
    "Drink a glass of water as soon as you wake up",
    "Stretch for 5 minutes before checking your phone",
    "A healthy breakfast fuels your focus for the day",
    "Morning sunlight helps regulate your sleep cycle",
    "Set one achievable goal for today",
]
AFTERNOON_TIPS = [
    "Take a 10-minute walk after lunch",
    "Stay hydrated — aim for 6–8 glasses by now",
    "Avoid heavy carbs in the mid-afternoon slump",
    "A 20-minute nap can restore afternoon focus",
    "Check your posture — sit up straight!",
]
EVENING_TIPS = [
    "Avoid screens 1 hour before bed",
    "Light stretching before sleep improves recovery",
    "Prep tomorrow's healthy meals tonight",
    "Write 3 things you're grateful for today",
    "Keep your sleep schedule consistent",
]

WELLNESS_CHALLENGES = [
    {"title": "Drink 8 Glasses", "icon": "💧", "unit": "glasses"},
    {"title": "Walk 8,000 Steps", "icon": "👟", "unit": "steps"},
    {"title": "5-min Meditation", "icon": "🧘", "unit": "minutes"},
    {"title": "No Junk Food", "icon": "🥗", "unit": "goal"},
    {"title": "Sleep 8 Hours", "icon": "😴", "unit": "hours"},
    {"title": "30-min Workout", "icon": "💪", "unit": "minutes"},
]


class DailyOverviewModule:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.back_btn = BackButton()

        # Pick quote for the day (seed by date so it doesn't change mid-day)
        today = datetime.now().toordinal()
        random.seed(today)
        self.quote, self.quote_author = random.choice(QUOTES)
        self.daily_challenges = random.sample(WELLNESS_CHALLENGES, 4)
        random.seed()  # unseed

        self._anim = 0.0

    def update(self, frame, cursor_x, cursor_y, click_fired, go_back):
        self._anim += 0.03
        if go_back or (self.back_btn.is_hovered(cursor_x, cursor_y) and click_fired):
            return "back"
        return None

    def draw(self, frame, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cursor_x, cursor_y))

        now = datetime.now()
        hour = now.hour

        # ---- Big clock ----
        time_str = now.strftime("%H:%M")
        date_str = now.strftime("%A, %d %B %Y")

        clock_font = get_font(110, bold=True)
        clock_surf = clock_font.render(time_str, True, COLOR_TEXT_PRIMARY)
        cx = (SCREEN_WIDTH - clock_surf.get_width()) // 2
        self.screen.blit(clock_surf, (cx, 80))

        draw_text(self.screen, date_str, SCREEN_WIDTH//2, 200,
                  size=FONT_MEDIUM, color=COLOR_TEXT_SECONDARY, center=True)

        # ---- Greeting ----
        if 5 <= hour < 12:
            greeting = "Good Morning"
            tip_pool = MORNING_TIPS
            greet_color = (255, 179, 0)
        elif 12 <= hour < 17:
            greeting = "Good Afternoon"
            tip_pool = AFTERNOON_TIPS
            greet_color = COLOR_ACCENT
        else:
            greeting = "Good Evening"
            tip_pool = EVENING_TIPS
            greet_color = (175, 82, 222)

        draw_text(self.screen, f"{greeting}, {self.profile['name']}!",
                  SCREEN_WIDTH//2, 256, size=FONT_LARGE,
                  bold=True, color=greet_color, center=True)

        # ---- Animated divider ----
        div_y = 316
        t = self._anim
        for i in range(60):
            x = SCREEN_WIDTH//2 - 300 + i*10
            wave = int(math.sin(t + i*0.3) * 3)
            pygame.draw.circle(self.screen, (*COLOR_ACCENT, 120),
                               (x, div_y + wave), 2)

        # ---- Left column: Quote + Tip ----
        lx, ly = 80, 340
        col_w = SCREEN_WIDTH//2 - 120

        # Quote card
        draw_shadow(self.screen, (lx, ly, col_w, 160), CORNER_RADIUS)
        draw_rounded_rect(self.screen, (255,255,255), (lx, ly, col_w, 160), CORNER_RADIUS)
        draw_rounded_rect(self.screen, COLOR_ACCENT, (lx, ly, 5, 160), 3)
        draw_text(self.screen, "💬  Quote of the Day", lx+20, ly+16,
                  size=FONT_TINY, bold=True, color=COLOR_ACCENT)
        h = draw_text_wrapped(self.screen, f'"{self.quote}"',
                              lx+20, ly+46, col_w-40, size=FONT_SMALL,
                              color=COLOR_TEXT_PRIMARY)
        draw_text(self.screen, f"— {self.quote_author}",
                  lx+20, ly+50+h, size=FONT_TINY,
                  color=COLOR_TEXT_SECONDARY)

        # Tip card
        tip_y = ly + 180
        tip = tip_pool[now.minute % len(tip_pool)]
        draw_shadow(self.screen, (lx, tip_y, col_w, 100), CORNER_RADIUS)
        draw_rounded_rect(self.screen, (255,255,255), (lx, tip_y, col_w, 100), CORNER_RADIUS)
        draw_rounded_rect(self.screen, greet_color, (lx, tip_y, 5, 100), 3)
        draw_text(self.screen, "💡  Today's Tip", lx+20, tip_y+14,
                  size=FONT_TINY, bold=True, color=greet_color)
        draw_text_wrapped(self.screen, tip, lx+20, tip_y+42,
                          col_w-40, size=FONT_SMALL, color=COLOR_TEXT_PRIMARY)

        # ---- Right column: Daily challenges ----
        rx = SCREEN_WIDTH//2 + 40
        ry = 340
        rcol_w = SCREEN_WIDTH - rx - 80

        draw_text(self.screen, "Today's Wellness Goals", rx, ry,
                  size=FONT_MEDIUM, bold=True)
        ry += 48
        ch_w = (rcol_w - 20) // 2
        for i, ch in enumerate(self.daily_challenges):
            col = i % 2
            row = i // 2
            cx2 = rx + col * (ch_w + 20)
            cy2 = ry + row * 120
            pulse = int(math.sin(self._anim * 1.5 + i) * 4)
            draw_shadow(self.screen, (cx2, cy2, ch_w, 100), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255,255,255), (cx2, cy2, ch_w, 100), CORNER_RADIUS)
            draw_text(self.screen, ch['icon'], cx2+ch_w//2, cy2+14,
                      size=FONT_LARGE, center=True)
            draw_text(self.screen, ch['title'], cx2+ch_w//2, cy2+64,
                      size=FONT_TINY, bold=True, center=True, color=COLOR_TEXT_PRIMARY)

        # ---- Bottom: Session summary ----
        summary_y = ry + len(self.daily_challenges)//2 * 120 + 20
        s = self.profile['stats']
        draw_shadow(self.screen, (rx, summary_y, rcol_w, 90), CORNER_RADIUS)
        draw_rounded_rect(self.screen, (255,255,255), (rx, summary_y, rcol_w, 90), CORNER_RADIUS)
        draw_text(self.screen, "All-time Stats", rx+16, summary_y+12,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        mini = [
            (str(s['skin_scans']), "Skin Scans"),
            (str(s['gym_sessions']), "Gym Sessions"),
            (str(s['diet_plans_generated']), "Diet Plans"),
        ]
        seg_w = rcol_w // 3
        for i, (val, label) in enumerate(mini):
            sx2 = rx + i * seg_w + seg_w//2
            draw_text(self.screen, val, sx2, summary_y+36,
                      size=FONT_MEDIUM, bold=True, color=COLOR_ACCENT, center=True)
            draw_text(self.screen, label, sx2, summary_y+64,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)

    def release(self):
        pass
