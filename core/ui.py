# core/ui.py — Shared Apple-style minimal UI components for pygame

import pygame
import math
import time
from config import (
    COLOR_BG, COLOR_CARD, COLOR_ACCENT, COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY, CORNER_RADIUS, FONT_LARGE, FONT_MEDIUM,
    FONT_SMALL, FONT_TINY, SCREEN_WIDTH, SCREEN_HEIGHT
)


# ------------------------------------------------------------------ #
#  Font cache                                                           #
# ------------------------------------------------------------------ #
_font_cache = {}

def get_font(size, bold=False):
    key = (size, bold)
    if key not in _font_cache:
        try:
            # Try SF-style system font first
            _font_cache[key] = pygame.font.SysFont('helveticaneue', size, bold=bold)
        except:
            _font_cache[key] = pygame.font.SysFont('helvetica', size, bold=bold)
    return _font_cache[key]


# ------------------------------------------------------------------ #
#  Rounded rectangle helper                                             #
# ------------------------------------------------------------------ #
def draw_rounded_rect(surface, color, rect, radius=CORNER_RADIUS, alpha=255):
    """Draw a rounded rectangle. Supports alpha via a temp surface."""
    if alpha < 255:
        tmp = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        _draw_rr(tmp, (*color[:3], alpha), (0, 0, rect[2], rect[3]), radius)
        surface.blit(tmp, (rect[0], rect[1]))
    else:
        _draw_rr(surface, color, rect, radius)


def _draw_rr(surface, color, rect, radius):
    x, y, w, h = rect
    r = min(radius, w // 2, h // 2)
    pygame.draw.rect(surface, color, (x + r, y, w - 2*r, h))
    pygame.draw.rect(surface, color, (x, y + r, w, h - 2*r))
    pygame.draw.circle(surface, color, (x + r, y + r), r)
    pygame.draw.circle(surface, color, (x + w - r, y + r), r)
    pygame.draw.circle(surface, color, (x + r, y + h - r), r)
    pygame.draw.circle(surface, color, (x + w - r, y + h - r), r)


def draw_shadow(surface, rect, radius=CORNER_RADIUS, blur=8, alpha=25):
    """Draw a soft shadow under a card."""
    for i in range(blur, 0, -1):
        a = int(alpha * (i / blur) ** 2)
        shadow_rect = (rect[0] - i, rect[1] + i, rect[2] + i*2, rect[3] + i*2)
        draw_rounded_rect(surface, (0, 0, 0), shadow_rect, radius + i, a)


# ------------------------------------------------------------------ #
#  Card component                                                        #
# ------------------------------------------------------------------ #
class Card:
    def __init__(self, x, y, w, h, color=None, radius=CORNER_RADIUS):
        self.rect = (x, y, w, h)
        self.color = color or COLOR_CARD
        self.radius = radius

    def draw(self, surface):
        draw_shadow(surface, self.rect, self.radius)
        draw_rounded_rect(surface, self.color, self.rect, self.radius)

    def is_hovered(self, cx, cy):
        x, y, w, h = self.rect
        return x <= cx <= x + w and y <= cy <= y + h


# ------------------------------------------------------------------ #
#  Button component                                                      #
# ------------------------------------------------------------------ #
class Button:
    def __init__(self, x, y, w, h, label, color=None, text_color=None,
                 font_size=None, radius=CORNER_RADIUS, icon=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.label = label
        self.color = color or COLOR_ACCENT
        self.text_color = text_color or (255, 255, 255)
        self.font_size = font_size or FONT_SMALL
        self.radius = radius
        self.icon = icon
        self._hover = False
        self._press_time = 0

    def draw(self, surface, hovered=False):
        self._hover = hovered
        # Slight scale on hover
        scale = 1.03 if hovered else 1.0
        w = int(self.rect.w * scale)
        h = int(self.rect.h * scale)
        x = self.rect.x - (w - self.rect.w) // 2
        y = self.rect.y - (h - self.rect.h) // 2
        rect = (x, y, w, h)

        draw_shadow(surface, rect, self.radius)

        # Color slightly brighter on hover
        c = self.color
        if hovered:
            c = tuple(min(255, v + 20) for v in c)
        draw_rounded_rect(surface, c, rect, self.radius)

        font = get_font(self.font_size, bold=True)
        text = f"{self.icon}  {self.label}" if self.icon else self.label
        surf = font.render(text, True, self.text_color)
        tx = x + (w - surf.get_width()) // 2
        ty = y + (h - surf.get_height()) // 2
        surface.blit(surf, (tx, ty))

    def is_hovered(self, cx, cy):
        return self.rect.collidepoint(cx, cy)


# ------------------------------------------------------------------ #
#  Text helpers                                                          #
# ------------------------------------------------------------------ #
def draw_text(surface, text, x, y, size=FONT_SMALL, color=None,
              bold=False, center=False, alpha=255):
    color = color or COLOR_TEXT_PRIMARY
    font = get_font(size, bold=bold)
    surf = font.render(text, True, color)
    if alpha < 255:
        surf.set_alpha(alpha)
    if center:
        x -= surf.get_width() // 2
    surface.blit(surf, (x, y))
    return surf.get_width(), surf.get_height()


def draw_text_wrapped(surface, text, x, y, max_width, size=FONT_SMALL,
                       color=None, line_spacing=8):
    """Draw word-wrapped text. Returns total height used."""
    color = color or COLOR_TEXT_PRIMARY
    font = get_font(size)
    words = text.split()
    lines = []
    current = []
    for word in words:
        test = ' '.join(current + [word])
        if font.size(test)[0] <= max_width:
            current.append(word)
        else:
            if current:
                lines.append(' '.join(current))
            current = [word]
    if current:
        lines.append(' '.join(current))

    line_h = font.get_height() + line_spacing
    for i, line in enumerate(lines):
        surf = font.render(line, True, color)
        surface.blit(surf, (x, y + i * line_h))
    return len(lines) * line_h


# ------------------------------------------------------------------ #
#  Progress bar                                                          #
# ------------------------------------------------------------------ #
def draw_progress_bar(surface, x, y, w, h, value, max_value,
                       color=None, bg_color=None, radius=None):
    color = color or COLOR_ACCENT
    bg_color = bg_color or (220, 220, 225)
    radius = radius or h // 2
    ratio = min(1.0, max(0.0, value / max_value))

    draw_rounded_rect(surface, bg_color, (x, y, w, h), radius)
    if ratio > 0:
        fill_w = max(radius * 2, int(w * ratio))
        draw_rounded_rect(surface, color, (x, y, fill_w, h), radius)


# ------------------------------------------------------------------ #
#  Pill / tag badge                                                      #
# ------------------------------------------------------------------ #
def draw_pill(surface, text, x, y, color=None, text_color=None, size=FONT_TINY):
    color = color or COLOR_ACCENT
    text_color = text_color or (255, 255, 255)
    font = get_font(size, bold=True)
    tw, th = font.size(text)
    pad_x, pad_y = 14, 7
    w = tw + pad_x * 2
    h = th + pad_y * 2
    draw_rounded_rect(surface, color, (x, y, w, h), h // 2)
    surf = font.render(text, True, text_color)
    surface.blit(surf, (x + pad_x, y + pad_y))
    return w, h


# ------------------------------------------------------------------ #
#  Back button (top-left arrow)                                          #
# ------------------------------------------------------------------ #
class BackButton:
    def __init__(self, x=40, y=40, size=52):
        self.rect = pygame.Rect(x, y, size, size)
        self.size = size

    def draw(self, surface, hovered=False):
        c = (230, 230, 235) if not hovered else (210, 210, 215)
        draw_shadow(surface, (self.rect.x, self.rect.y, self.rect.w, self.rect.h), self.size // 2)
        draw_rounded_rect(surface, c,
                          (self.rect.x, self.rect.y, self.rect.w, self.rect.h),
                          self.rect.w // 2)
        font = get_font(FONT_MEDIUM, bold=True)
        surf = font.render('‹', True, COLOR_TEXT_PRIMARY)
        cx = self.rect.x + (self.rect.w - surf.get_width()) // 2
        cy = self.rect.y + (self.rect.h - surf.get_height()) // 2
        surface.blit(surf, (cx, cy))

    def is_hovered(self, cx, cy):
        return self.rect.collidepoint(cx, cy)


# ------------------------------------------------------------------ #
#  Animated loading spinner                                              #
# ------------------------------------------------------------------ #
def draw_spinner(surface, cx, cy, radius=24, color=None, thickness=4):
    color = color or COLOR_ACCENT
    angle = (time.time() * 300) % 360
    arc_start = math.radians(angle)
    arc_end = math.radians(angle + 270)
    rect = pygame.Rect(cx - radius, cy - radius, radius * 2, radius * 2)
    pygame.draw.arc(surface, color, rect, arc_start, arc_end, thickness)


# ------------------------------------------------------------------ #
#  Top status bar (clock + user name)                                    #
# ------------------------------------------------------------------ #
def draw_status_bar(surface, profile_name="Guest"):
    import datetime
    now = datetime.datetime.now()
    time_str = now.strftime("%H:%M")
    date_str = now.strftime("%A, %B %d")

    # Left: date
    draw_text(surface, date_str, 48, 24, size=FONT_TINY,
              color=COLOR_TEXT_SECONDARY)
    # Center: time
    draw_text(surface, time_str, SCREEN_WIDTH // 2, 16,
              size=FONT_MEDIUM, bold=True, center=True)
    # Right: user
    name_text = f"● {profile_name}"
    font = get_font(FONT_TINY, bold=True)
    tw = font.size(name_text)[0]
    draw_text(surface, name_text, SCREEN_WIDTH - tw - 48, 24,
              size=FONT_TINY, color=COLOR_ACCENT, bold=True)


# ------------------------------------------------------------------ #
#  Input field (for keyboard text entry)                                 #
# ------------------------------------------------------------------ #
class TextInput:
    def __init__(self, x, y, w, h, placeholder="", font_size=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.placeholder = placeholder
        self.font_size = font_size or FONT_SMALL
        self.text = ""
        self.active = False
        self._cursor_blink = 0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if self.active and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.active = False
            elif event.unicode.isprintable():
                self.text += event.unicode

    def draw(self, surface):
        border_color = COLOR_ACCENT if self.active else (210, 210, 215)
        draw_rounded_rect(surface, COLOR_CARD, self.rect, 12)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=12)

        font = get_font(self.font_size)
        if self.text:
            surf = font.render(self.text, True, COLOR_TEXT_PRIMARY)
        else:
            surf = font.render(self.placeholder, True, (180, 180, 185))
        surface.blit(surf, (self.rect.x + 16, self.rect.y + (self.rect.h - surf.get_height()) // 2))

        # Cursor blink
        if self.active:
            self._cursor_blink = (self._cursor_blink + 1) % 60
            if self._cursor_blink < 30:
                cx = self.rect.x + 16 + font.size(self.text)[0] + 2
                cy = self.rect.y + 10
                pygame.draw.line(surface, COLOR_TEXT_PRIMARY,
                                 (cx, cy), (cx, self.rect.y + self.rect.h - 10), 2)
