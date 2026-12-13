# screens/home_screen.py — Main home screen with module grid

import pygame
import math
import time
from datetime import datetime
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_shadow,
                      draw_status_bar, get_font, draw_pill, Button)


class HomeScreen:
    """
    Displays the module grid.
    Returns a module id string when user selects a module.
    """

    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self._anim = 0.0
        self._module_rects = {}
        self._build_layout()
        self.btn_switch = Button(SCREEN_WIDTH - 280, SCREEN_HEIGHT - 130, 220, 54,
                                 "Switch User", color=(230, 230, 235),
                                 text_color=COLOR_TEXT_PRIMARY)

    def _build_layout(self):
        modules = [
            {"id": "skin",     "label": "Skin Analysis",   "sub": "Scan & analyse your skin",    "icon": "✦", "color": (255, 149, 0)},
            {"id": "gym",      "label": "Gym & Posture",   "sub": "Workout with real-time tips",  "icon": "◈", "color": (52, 199, 89)},
            {"id": "diet",     "label": "Diet Plan",       "sub": "Personalised meal planning",   "icon": "❋", "color": (0, 122, 255)},
            {"id": "dash",     "label": "My Progress",     "sub": "Track your health journey",    "icon": "◎", "color": (175, 82, 222)},
            {"id": "overview", "label": "Daily Overview",  "sub": "Clock, tips & daily goals",    "icon": "◐", "color": (100, 180, 255)},
        ]
        self.modules = modules

        card_w = 340
        card_h = 200
        gap = 28
        cols = 3

        total_w = cols * card_w + (cols-1)*gap
        start_x = (SCREEN_WIDTH - total_w) // 2
        start_y = 160

        for i, m in enumerate(modules):
            col = i % cols
            row = i // cols
            x = start_x + col*(card_w+gap)
            y = start_y + row*(card_h+gap)
            self._module_rects[m['id']] = pygame.Rect(x, y, card_w, card_h)

    def update(self, cursor_x, cursor_y, click_fired, go_back):
        """Returns module id string if clicked, else None."""
        self._anim += 0.02
        if click_fired and self.btn_switch.is_hovered(cursor_x, cursor_y):
            return "switch_user"
        if click_fired:
            for mid, rect in self._module_rects.items():
                if rect.collidepoint(cursor_x, cursor_y):
                    return mid
        return None

    def draw(self, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])

        # Header
        now = datetime.now()
        hour = now.hour
        if 5 <= hour < 12:
            greet = "Good Morning"
        elif 12 <= hour < 17:
            greet = "Good Afternoon"
        else:
            greet = "Good Evening"

        name = self.profile['name']
        draw_text(self.screen, f"{greet}, {name}",
                  80, 72, size=FONT_MEDIUM, bold=True)
        draw_text(self.screen, "What would you like to do today?",
                  80, 112, size=FONT_SMALL, color=COLOR_TEXT_SECONDARY)

        # Guest badge
        if self.profile.get('_is_guest'):
            draw_pill(self.screen, "Guest Mode", SCREEN_WIDTH-220, 78,
                      color=(200, 200, 205), text_color=COLOR_TEXT_SECONDARY)

        # Module grid
        for m in self.modules:
            mid = m['id']
            rect = self._module_rects[mid]
            hovered = rect.collidepoint(cursor_x, cursor_y)

            # Card
            scale = 1.03 if hovered else 1.0
            w = int(rect.w * scale)
            h = int(rect.h * scale)
            x = rect.x - (w - rect.w)//2
            y = rect.y - (h - rect.h)//2

            draw_shadow(self.screen, (x, y, w, h), CORNER_RADIUS, blur=10, alpha=28)
            bg = (252, 253, 255) if hovered else (255, 255, 255)
            draw_rounded_rect(self.screen, bg, (x, y, w, h), CORNER_RADIUS)

            # Color accent strip at top
            draw_rounded_rect(self.screen, m['color'], (x, y, w, 6), 4)

            # Animated glow dot on hover
            if hovered:
                pulse = abs(math.sin(self._anim * 4)) * 12
                glow_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
                pygame.draw.circle(glow_surf, (*m['color'], 40), (40, 40), int(28 + pulse))
                self.screen.blit(glow_surf, (x + 20, y + 24))

            # Icon
            icon_font = get_font(52, bold=True)
            icon_surf = icon_font.render(m['icon'], True, m['color'])
            self.screen.blit(icon_surf, (x + 28, y + 28))

            # Labels
            draw_text(self.screen, m['label'], x+28, y+92,
                      size=FONT_MEDIUM, bold=True)
            draw_text(self.screen, m['sub'], x+28, y+130,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

            # Arrow on hover
            if hovered:
                arrow_font = get_font(FONT_LARGE, bold=True)
                arrow = arrow_font.render('›', True, m['color'])
                self.screen.blit(arrow, (x + w - 52, y + h//2 - arrow.get_height()//2))

        self.btn_switch.draw(self.screen, self.btn_switch.is_hovered(cursor_x, cursor_y))

        # Bottom hint
        draw_text(self.screen,
                  "✌  Point your index + middle finger and hold to click  ·  Open palm = Home  ·  Fist = Back",
                  SCREEN_WIDTH//2, SCREEN_HEIGHT - 36,
                  size=FONT_TINY, color=(180, 180, 185), center=True)
