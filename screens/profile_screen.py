# screens/profile_screen.py — Profile selection, creation and guest mode
# First screen users see when launching Smart Mirror

import pygame
import time
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_shadow, Button, BackButton, get_font,
                      TextInput, draw_pill, OnScreenKeyboard)
from core.profiles import (list_profiles, load_profile, create_profile,
                            get_guest_profile, profile_exists,
                            is_valid_name)


STATES = ["select", "new_user_form", "new_user_stats"]


class ProfileScreen:
    """
    Returns a profile dict when user is selected/created,
    or None while still showing the screen.
    """

    def __init__(self, screen):
        self.screen = screen
        self.state = "select"
        self.profiles = list_profiles()
        self.error_msg = ""
        self._anim = 0.0
        self._selected_profile = None

        # New user form inputs
        self.inp_name   = TextInput(SCREEN_WIDTH//2-200, 300, 400, 56,
                                    placeholder="Your name", font_size=FONT_MEDIUM)
        self.inp_age    = TextInput(SCREEN_WIDTH//2-200, 280, 180, 52,
                                    placeholder="Age", font_size=FONT_SMALL)
        self.inp_height = TextInput(SCREEN_WIDTH//2-200+200, 280, 180, 52,
                                    placeholder="Height (cm)", font_size=FONT_SMALL)
        self.inp_weight = TextInput(SCREEN_WIDTH//2-200, 352, 180, 52,
                                    placeholder="Weight (kg)", font_size=FONT_SMALL)

        self.gender_options = ["Male", "Female", "Other"]
        self.selected_gender = None

        # Buttons
        self.btn_guest = Button(
            SCREEN_WIDTH//2-130, SCREEN_HEIGHT-110,
            260, 58, "Continue as Guest",
            color=(230, 230, 235), text_color=COLOR_TEXT_PRIMARY,
        )
        self.btn_new = Button(
            SCREEN_WIDTH//2-130, SCREEN_HEIGHT-186,
            260, 58, "Create New Profile",
            color=COLOR_ACCENT,
        )
        self.btn_create = Button(
            SCREEN_WIDTH//2-130, SCREEN_HEIGHT-120,
            260, 58, "Create Profile",
            color=COLOR_ACCENT,
        )
        self.btn_skip_stats = Button(
            SCREEN_WIDTH//2-130, SCREEN_HEIGHT-60,
            260, 46, "Skip for now",
            color=(220,220,225), text_color=COLOR_TEXT_SECONDARY,
            font_size=FONT_TINY,
        )
        self.back_btn = BackButton()
        self._pending_profile = None

        # On-screen keyboards, so a profile can be made with hand gestures
        # alone (the mirror has no physical keyboard)
        self.kb_letters = OnScreenKeyboard(
            ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM", ["SPACE", "DEL"]],
            top=430, max_len=30)
        self.kb_numbers = OnScreenKeyboard(
            ["123", "456", "789", [".", "0", "DEL"]],
            top=560, key_w=80, key_h=58, max_len=5, numeric=True)

    def handle_event(self, event):
        """Pass pygame events for keyboard input in text fields."""
        if self.state == "new_user_form":
            self.inp_name.handle_event(event)
        elif self.state == "new_user_stats":
            self.inp_age.handle_event(event)
            self.inp_height.handle_event(event)
            self.inp_weight.handle_event(event)

    def update(self, cursor_x, cursor_y, click_fired, go_back):
        """
        Returns a profile dict when a profile is chosen, else None.
        """
        self._anim += 0.025

        if go_back and self.state != "select":
            self.state = "select"
            self.error_msg = ""
            return None

        # A hand-gesture click on a text box selects it, same as a mouse click
        if click_fired:
            for inp in self._inputs():
                if inp.rect.collidepoint(cursor_x, cursor_y):
                    self._focus(inp)

        if self.state == "select":
            return self._update_select(cursor_x, cursor_y, click_fired)

        elif self.state == "new_user_form":
            return self._update_form(cursor_x, cursor_y, click_fired)

        elif self.state == "new_user_stats":
            return self._update_stats(cursor_x, cursor_y, click_fired)

        return None

    def _inputs(self):
        if self.state == "new_user_form":
            return [self.inp_name]
        if self.state == "new_user_stats":
            return [self.inp_age, self.inp_height, self.inp_weight]
        return []

    def _focus(self, inp):
        for other in (self.inp_name, self.inp_age, self.inp_height, self.inp_weight):
            other.active = other is inp

    # ---------------------------------------------------------------- #
    def _update_select(self, cx, cy, click):
        if click:
            # Guest
            if self.btn_guest.is_hovered(cx, cy):
                return get_guest_profile()
            # New profile
            if self.btn_new.is_hovered(cx, cy):
                self.state = "new_user_form"
                self.error_msg = ""
                self._focus(self.inp_name)
                return None
            # Existing profile tiles
            for i, name in enumerate(self.profiles):
                rect = self._profile_tile_rect(i)
                if rect.collidepoint(cx, cy):
                    return load_profile(name)
        return None

    def _profile_tile_rect(self, index):
        cols = 3
        tile_w, tile_h = 280, 160
        total_w = min(len(self.profiles), cols) * tile_w + (min(len(self.profiles), cols)-1)*20
        start_x = (SCREEN_WIDTH - total_w) // 2
        col = index % cols
        row = index // cols
        x = start_x + col*(tile_w+20)
        y = 280 + row*(tile_h+20)
        return pygame.Rect(x, y, tile_w, tile_h)

    def _update_form(self, cx, cy, click):
        if click:
            key = self.kb_letters.hit(cx, cy)
            if key:
                self.kb_letters.type_into(self.inp_name, key)
                self._focus(self.inp_name)
                return None
            if self.btn_create.is_hovered(cx, cy):
                name = self.inp_name.text.strip()
                if not name:
                    self.error_msg = "Please enter a name"
                elif not is_valid_name(name):
                    self.error_msg = "Use letters, numbers and spaces only"
                elif profile_exists(name):
                    self.error_msg = f'Profile "{name}" already exists'
                else:
                    self._pending_profile = create_profile(name)
                    self.state = "new_user_stats"
                    self.error_msg = ""
                    self._focus(self.inp_age)
            if self.back_btn.is_hovered(cx, cy):
                self.state = "select"
        return None

    def _update_stats(self, cx, cy, click):
        if click:
            key = self.kb_numbers.hit(cx, cy)
            if key:
                target = next((i for i in (self.inp_age, self.inp_height, self.inp_weight)
                               if i.active), self.inp_age)
                self.kb_numbers.type_into(target, key)
                self._focus(target)
                return None
            # Gender selection
            for i, g in enumerate(self.gender_options):
                rect = self._gender_rect(i)
                if rect.collidepoint(cx, cy):
                    self.selected_gender = g

            if self.btn_create.is_hovered(cx, cy):
                p = self._pending_profile
                try:
                    age = int(self.inp_age.text) if self.inp_age.text else None
                    height = float(self.inp_height.text) if self.inp_height.text else None
                    weight = float(self.inp_weight.text) if self.inp_weight.text else None
                except ValueError:
                    self.error_msg = "Please enter valid numbers"
                    return None
                p['age'] = age
                p['height_cm'] = height
                p['weight_kg'] = weight
                p['gender'] = self.selected_gender
                from core.profiles import save_profile
                save_profile(p)
                return p

            if self.btn_skip_stats.is_hovered(cx, cy):
                return self._pending_profile

            if self.back_btn.is_hovered(cx, cy):
                self.state = "new_user_form"
        return None

    def _gender_rect(self, index):
        w, h = 140, 52
        total_w = len(self.gender_options)*w + (len(self.gender_options)-1)*16
        start_x = SCREEN_WIDTH//2 - total_w//2
        return pygame.Rect(start_x + index*(w+16), 440, w, h)

    # ---------------------------------------------------------------- #
    def draw(self, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)

        if self.state == "select":
            self._draw_select(cursor_x, cursor_y)
        elif self.state == "new_user_form":
            self._draw_form(cursor_x, cursor_y)
        elif self.state == "new_user_stats":
            self._draw_stats(cursor_x, cursor_y)

    def _draw_select(self, cx, cy):
        import math
        # Title
        draw_text(self.screen, "Smart Mirror", SCREEN_WIDTH//2, 80,
                  size=FONT_LARGE+12, bold=True, center=True)
        draw_text(self.screen, "Who's using the mirror today?",
                  SCREEN_WIDTH//2, 148, size=FONT_MEDIUM,
                  color=COLOR_TEXT_SECONDARY, center=True)

        # Animated dots decoration
        for i in range(8):
            x = SCREEN_WIDTH//2 - 140 + i*40
            a = self._anim + i*0.4
            y = 192 + int(math.sin(a)*4)
            pygame.draw.circle(self.screen, (*COLOR_ACCENT, 100), (x, y), 3)

        # Profile tiles
        if self.profiles:
            for i, name in enumerate(self.profiles):
                rect = self._profile_tile_rect(i)
                hovered = rect.collidepoint(cx, cy)
                draw_shadow(self.screen, rect, CORNER_RADIUS)
                bg = (248, 250, 255) if hovered else (255, 255, 255)
                draw_rounded_rect(self.screen, bg, rect, CORNER_RADIUS)
                if hovered:
                    pygame.draw.rect(self.screen, COLOR_ACCENT, rect, 2,
                                     border_radius=CORNER_RADIUS)

                # Avatar circle
                av_cx = rect.x + rect.w//2
                av_cy = rect.y + 54
                pygame.draw.circle(self.screen, (*COLOR_ACCENT, 40),
                                   (av_cx, av_cy), 34)
                pygame.draw.circle(self.screen, COLOR_ACCENT,
                                   (av_cx, av_cy), 34, 2)
                draw_text(self.screen, name[0].upper(), av_cx, av_cy-18,
                          size=FONT_LARGE, bold=True, color=COLOR_ACCENT, center=True)

                draw_text(self.screen, name, av_cx, rect.y+102,
                          size=FONT_SMALL, bold=True, center=True)
                draw_text(self.screen, "Tap to sign in", av_cx, rect.y+130,
                          size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)
        else:
            draw_text(self.screen, "No profiles yet — create one below!",
                      SCREEN_WIDTH//2, 340, size=FONT_MEDIUM,
                      color=COLOR_TEXT_SECONDARY, center=True)

        # Bottom buttons
        self.btn_new.draw(self.screen, self.btn_new.is_hovered(cx, cy))
        self.btn_guest.draw(self.screen, self.btn_guest.is_hovered(cx, cy))

        if self.error_msg:
            draw_text(self.screen, self.error_msg, SCREEN_WIDTH//2,
                      SCREEN_HEIGHT-220, size=FONT_TINY,
                      color=COLOR_ACCENT3, center=True)

    def _draw_form(self, cx, cy):
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cx, cy))

        draw_text(self.screen, "Create New Profile", SCREEN_WIDTH//2, 100,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, "Enter your name to get started",
                  SCREEN_WIDTH//2, 158, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        draw_text(self.screen, "Your Name", SCREEN_WIDTH//2-200, 272,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        self.inp_name.draw(self.screen)

        if self.error_msg:
            draw_text(self.screen, self.error_msg, SCREEN_WIDTH//2,
                      380, size=FONT_TINY, color=COLOR_ACCENT3, center=True)

        self.kb_letters.draw(self.screen, cx, cy)

        self.btn_create.draw(self.screen, self.btn_create.is_hovered(cx, cy))

    def _draw_stats(self, cx, cy):
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cx, cy))

        draw_text(self.screen, "Body Stats (Optional)", SCREEN_WIDTH//2, 100,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen,
                  "Helps us personalise your diet plan and BMI",
                  SCREEN_WIDTH//2, 158, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        draw_text(self.screen, "Age", SCREEN_WIDTH//2-200, 262,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        draw_text(self.screen, "Height (cm)", SCREEN_WIDTH//2, 262,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        self.inp_age.draw(self.screen)
        self.inp_height.draw(self.screen)

        draw_text(self.screen, "Weight (kg)", SCREEN_WIDTH//2-200, 334,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        self.inp_weight.draw(self.screen)

        draw_text(self.screen, "Gender", SCREEN_WIDTH//2-200, 416,
                  size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
        for i, g in enumerate(self.gender_options):
            rect = self._gender_rect(i)
            selected = self.selected_gender == g
            hovered = rect.collidepoint(cx, cy)
            bg = (240, 247, 255) if selected else (255, 255, 255)
            draw_shadow(self.screen, rect, 12)
            draw_rounded_rect(self.screen, bg, rect, 12)
            if selected:
                pygame.draw.rect(self.screen, COLOR_ACCENT, rect, 2, border_radius=12)
            draw_text(self.screen, g, rect.centerx, rect.y+14,
                      size=FONT_SMALL, center=True,
                      bold=selected, color=COLOR_ACCENT if selected else COLOR_TEXT_PRIMARY)

        if self.error_msg:
            draw_text(self.screen, self.error_msg, SCREEN_WIDTH//2,
                      512, size=FONT_TINY, color=COLOR_ACCENT3, center=True)

        self.kb_numbers.draw(self.screen, cx, cy)
        if not self.error_msg:
            draw_text(self.screen, "Select a box, then type with the keypad",
                      SCREEN_WIDTH//2, 524, size=FONT_TINY,
                      color=COLOR_TEXT_SECONDARY, center=True)

        self.btn_create.label = "Save & Start"
        self.btn_create.draw(self.screen, self.btn_create.is_hovered(cx, cy))
        self.btn_skip_stats.draw(self.screen, self.btn_skip_stats.is_hovered(cx, cy))
