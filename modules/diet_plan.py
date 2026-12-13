# modules/diet_plan.py — Personalized Diet Plan Generator
# Generates diet plans based on user stats + goals
# No internet required — all logic is local

import pygame
import time
import math
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import *
from core.ui import (draw_rounded_rect, draw_text, draw_text_wrapped,
                      draw_progress_bar, draw_pill, BackButton,
                      draw_status_bar, draw_shadow, Button, get_font, Card)
from core.profiles import add_diet_plan, update_body_stats


# ------------------------------------------------------------------ #
#  Diet Plan Engine                                                     #
# ------------------------------------------------------------------ #
MEAL_DB = {
    "weight_loss": {
        "breakfast": [
            {"name": "Greek Yogurt + Berries", "cal": 180, "protein": 18, "carbs": 22, "fat": 3},
            {"name": "Oats + Banana + Almonds", "cal": 290, "protein": 10, "carbs": 48, "fat": 8},
            {"name": "Egg White Omelette + Toast", "cal": 220, "protein": 22, "carbs": 24, "fat": 4},
            {"name": "Smoothie Bowl (spinach, banana, protein)", "cal": 260, "protein": 20, "carbs": 38, "fat": 4},
        ],
        "lunch": [
            {"name": "Grilled Chicken Salad", "cal": 320, "protein": 35, "carbs": 18, "fat": 10},
            {"name": "Tuna Wrap + Mixed Greens", "cal": 350, "protein": 30, "carbs": 36, "fat": 9},
            {"name": "Lentil Soup + Brown Bread", "cal": 300, "protein": 16, "carbs": 44, "fat": 5},
            {"name": "Quinoa Buddha Bowl", "cal": 380, "protein": 18, "carbs": 52, "fat": 11},
        ],
        "dinner": [
            {"name": "Baked Salmon + Steamed Broccoli", "cal": 380, "protein": 40, "carbs": 12, "fat": 16},
            {"name": "Chicken Stir Fry + Cauliflower Rice", "cal": 340, "protein": 36, "carbs": 22, "fat": 9},
            {"name": "Turkey Lettuce Wraps", "cal": 280, "protein": 30, "carbs": 14, "fat": 10},
            {"name": "Grilled Fish + Roasted Vegetables", "cal": 360, "protein": 38, "carbs": 20, "fat": 12},
        ],
        "snacks": [
            {"name": "Apple + Peanut Butter", "cal": 190, "protein": 5, "carbs": 28, "fat": 8},
            {"name": "Handful of Almonds", "cal": 160, "protein": 6, "carbs": 6, "fat": 14},
            {"name": "Cottage Cheese + Cucumber", "cal": 120, "protein": 15, "carbs": 5, "fat": 3},
            {"name": "Protein Bar", "cal": 200, "protein": 20, "carbs": 22, "fat": 6},
        ]
    },
    "muscle_gain": {
        "breakfast": [
            {"name": "6 Egg Scramble + Wholegrain Toast", "cal": 480, "protein": 38, "carbs": 40, "fat": 16},
            {"name": "Oats + Protein Shake + Banana", "cal": 520, "protein": 42, "carbs": 68, "fat": 8},
            {"name": "Pancakes (protein) + Honey", "cal": 460, "protein": 36, "carbs": 58, "fat": 10},
            {"name": "Full Cooked Breakfast (eggs, beans, toast)", "cal": 580, "protein": 40, "carbs": 60, "fat": 18},
        ],
        "lunch": [
            {"name": "Chicken Rice Bowl + Avocado", "cal": 620, "protein": 48, "carbs": 68, "fat": 16},
            {"name": "Beef Burrito Bowl", "cal": 680, "protein": 44, "carbs": 72, "fat": 18},
            {"name": "Tuna Pasta + Olive Oil", "cal": 580, "protein": 42, "carbs": 64, "fat": 12},
            {"name": "Salmon + Sweet Potato + Greens", "cal": 600, "protein": 46, "carbs": 58, "fat": 16},
        ],
        "dinner": [
            {"name": "Steak + Brown Rice + Veggies", "cal": 720, "protein": 56, "carbs": 64, "fat": 20},
            {"name": "Chicken Pasta Bake", "cal": 680, "protein": 50, "carbs": 74, "fat": 16},
            {"name": "Beef Stew + Potatoes", "cal": 640, "protein": 48, "carbs": 60, "fat": 18},
            {"name": "Lamb Chops + Couscous", "cal": 700, "protein": 52, "carbs": 56, "fat": 22},
        ],
        "snacks": [
            {"name": "Protein Shake + Banana", "cal": 320, "protein": 30, "carbs": 38, "fat": 4},
            {"name": "Peanut Butter Toast x2", "cal": 380, "protein": 14, "carbs": 48, "fat": 18},
            {"name": "Greek Yogurt + Granola + Honey", "cal": 340, "protein": 18, "carbs": 52, "fat": 8},
            {"name": "Mixed Nuts + Dried Fruit", "cal": 360, "protein": 10, "carbs": 36, "fat": 22},
        ]
    },
    "maintenance": {
        "breakfast": [
            {"name": "Avocado Toast + Poached Eggs", "cal": 380, "protein": 20, "carbs": 34, "fat": 18},
            {"name": "Muesli + Milk + Berries", "cal": 350, "protein": 12, "carbs": 58, "fat": 8},
            {"name": "Smoothie + Whole Grain Bread", "cal": 360, "protein": 16, "carbs": 52, "fat": 8},
            {"name": "Omelette + Salad + Bread", "cal": 400, "protein": 24, "carbs": 32, "fat": 16},
        ],
        "lunch": [
            {"name": "Mixed Grain Bowl + Chicken", "cal": 480, "protein": 36, "carbs": 52, "fat": 12},
            {"name": "Sandwich + Side Salad + Fruit", "cal": 460, "protein": 28, "carbs": 56, "fat": 12},
            {"name": "Vegetable Curry + Rice", "cal": 500, "protein": 18, "carbs": 72, "fat": 14},
            {"name": "Wrap + Soup", "cal": 440, "protein": 26, "carbs": 54, "fat": 12},
        ],
        "dinner": [
            {"name": "Grilled Chicken + Vegetables + Potatoes", "cal": 520, "protein": 42, "carbs": 48, "fat": 12},
            {"name": "Pasta + Tomato Sauce + Salad", "cal": 540, "protein": 22, "carbs": 80, "fat": 12},
            {"name": "Baked Fish + Quinoa + Greens", "cal": 500, "protein": 40, "carbs": 44, "fat": 14},
            {"name": "Stir Fry + Noodles", "cal": 520, "protein": 28, "carbs": 68, "fat": 14},
        ],
        "snacks": [
            {"name": "Fruit + Yogurt", "cal": 200, "protein": 8, "carbs": 38, "fat": 3},
            {"name": "Hummus + Veg Sticks", "cal": 180, "protein": 7, "carbs": 22, "fat": 8},
            {"name": "Rice Cakes + Nut Butter", "cal": 220, "protein": 6, "carbs": 30, "fat": 10},
            {"name": "Cheese + Crackers", "cal": 240, "protein": 10, "carbs": 26, "fat": 12},
        ]
    }
}

WATER_TIPS = [
    "Drink 8–10 glasses of water daily",
    "Start every meal with a glass of water",
    "Carry a water bottle at all times",
    "Drink water 30 minutes before meals",
    "Add lemon or cucumber for flavour",
]

GENERAL_TIPS = [
    "Eat slowly and chew thoroughly",
    "Don't skip breakfast — it sets your metabolism",
    "Eat every 3–4 hours to stabilise blood sugar",
    "Avoid screens while eating",
    "Prep meals in advance to avoid bad choices",
    "Read nutrition labels carefully",
    "Limit processed and ultra-processed foods",
    "Prioritise whole foods over supplements",
]


def calculate_tdee(age, gender, height_cm, weight_kg, activity="moderate"):
    """Calculate Total Daily Energy Expenditure using Mifflin-St Jeor."""
    if not all([age, gender, height_cm, weight_kg]):
        return 2000  # Default

    age = int(age)
    height_cm = float(height_cm)
    weight_kg = float(weight_kg)

    if gender and gender.lower() in ('m', 'male', 'man'):
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9
    }
    return int(bmr * multipliers.get(activity, 1.55))


def generate_plan(goal, age, gender, height_cm, weight_kg, activity="moderate"):
    import random
    random.seed(int(time.time()) // 3600)   # Changes every hour

    tdee = calculate_tdee(age, gender, height_cm, weight_kg, activity)

    if goal == "weight_loss":
        target_cal = tdee - 400
        label = "Weight Loss"
    elif goal == "muscle_gain":
        target_cal = tdee + 300
        label = "Muscle Gain"
    else:
        target_cal = tdee
        label = "Maintenance"

    db = MEAL_DB[goal]
    breakfast = random.choice(db["breakfast"])
    lunch = random.choice(db["lunch"])
    dinner = random.choice(db["dinner"])
    snack1 = random.choice(db["snacks"])
    snack2 = random.choice([s for s in db["snacks"] if s != snack1])

    total_cal = breakfast['cal'] + lunch['cal'] + dinner['cal'] + snack1['cal'] + snack2['cal']
    total_protein = breakfast['protein'] + lunch['protein'] + dinner['protein'] + snack1['protein'] + snack2['protein']
    total_carbs = breakfast['carbs'] + lunch['carbs'] + dinner['carbs'] + snack1['carbs'] + snack2['carbs']
    total_fat = breakfast['fat'] + lunch['fat'] + dinner['fat'] + snack1['fat'] + snack2['fat']

    tips = random.sample(GENERAL_TIPS, 3)
    water = random.choice(WATER_TIPS)

    return {
        "goal": goal,
        "goal_label": label,
        "tdee": tdee,
        "target_cal": target_cal,
        "meals": {
            "breakfast": breakfast,
            "snack1": snack1,
            "lunch": lunch,
            "snack2": snack2,
            "dinner": dinner,
        },
        "totals": {
            "calories": total_cal,
            "protein": total_protein,
            "carbs": total_carbs,
            "fat": total_fat,
        },
        "tips": tips,
        "water_tip": water,
    }


# ------------------------------------------------------------------ #
#  Diet Plan Screen                                                     #
# ------------------------------------------------------------------ #
class DietPlanModule:
    def __init__(self, screen, profile):
        self.screen = screen
        self.profile = profile
        self.back_btn = BackButton()
        self.state = "setup"      # setup → plan
        self.plan = None

        # Setup state
        self.selected_goal = None
        self.selected_activity = None
        self.goals = [
            {"id": "weight_loss",  "label": "Lose Weight",    "icon": "↓", "color": (255, 59, 48)},
            {"id": "maintenance",  "label": "Stay Healthy",   "icon": "◎", "color": (0, 122, 255)},
            {"id": "muscle_gain",  "label": "Build Muscle",   "icon": "↑", "color": (52, 199, 89)},
        ]
        self.activities = [
            {"id": "sedentary",  "label": "Sedentary",    "desc": "Desk job, no exercise"},
            {"id": "light",      "label": "Light",        "desc": "1–2 workouts/week"},
            {"id": "moderate",   "label": "Moderate",     "desc": "3–4 workouts/week"},
            {"id": "active",     "label": "Active",       "desc": "5–6 workouts/week"},
        ]
        self._scroll = 0
        self._generate_btn = Button(
            SCREEN_WIDTH // 2 - 160, SCREEN_HEIGHT - 120,
            320, 58, "Generate My Plan",
            color=COLOR_ACCENT
        )
        self._regen_btn = Button(
            SCREEN_WIDTH - 320, SCREEN_HEIGHT - 100,
            240, 52, "New Plan",
            color=(100, 100, 120)
        )

    def update(self, frame, cursor_x, cursor_y, click_fired, go_back):
        if go_back or (self.back_btn.is_hovered(cursor_x, cursor_y) and click_fired):
            if self.state == "plan":
                self.state = "setup"
                return None
            self.release()
            return "back"

        if self.state == "setup" and click_fired:
            # Check goal selection
            goals_start_y = 200
            for i, g in enumerate(self.goals):
                x = (SCREEN_WIDTH - len(self.goals) * 260 - (len(self.goals)-1)*20) // 2 + i * 280
                y = goals_start_y
                rect = pygame.Rect(x, y, 260, 110)
                if rect.collidepoint(cursor_x, cursor_y):
                    self.selected_goal = g['id']

            # Activity selection
            act_start_y = 420
            for i, a in enumerate(self.activities):
                x = (SCREEN_WIDTH - len(self.activities) * 210 - (len(self.activities)-1)*16) // 2 + i * 226
                rect = pygame.Rect(x, act_start_y, 210, 80)
                if rect.collidepoint(cursor_x, cursor_y):
                    self.selected_activity = a['id']

            # Generate button
            if (self.selected_goal and self.selected_activity and
                    self._generate_btn.is_hovered(cursor_x, cursor_y)):
                self._do_generate()

        elif self.state == "plan" and click_fired:
            if self._regen_btn.is_hovered(cursor_x, cursor_y):
                self._do_generate()

        return None

    def _do_generate(self):
        p = self.profile
        self.plan = generate_plan(
            self.selected_goal,
            p.get('age'), p.get('gender'),
            p.get('height_cm'), p.get('weight_kg'),
            self.selected_activity or "moderate"
        )
        add_diet_plan(self.profile, {
            "goal": self.selected_goal,
            "totals": self.plan['totals'],
        })
        self.state = "plan"

    def draw(self, frame, cursor_x, cursor_y):
        self.screen.fill(COLOR_BG)
        draw_status_bar(self.screen, self.profile['name'])
        self.back_btn.draw(self.screen, self.back_btn.is_hovered(cursor_x, cursor_y))

        if self.state == "setup":
            self._draw_setup(cursor_x, cursor_y)
        else:
            self._draw_plan(cursor_x, cursor_y)

    def _draw_setup(self, cx, cy):
        draw_text(self.screen, "Your Diet Plan", SCREEN_WIDTH // 2, 100,
                  size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, "Tell us your goal and activity level",
                  SCREEN_WIDTH // 2, 158, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        # Goal selection
        draw_text(self.screen, "What's your goal?",
                  SCREEN_WIDTH // 2, 190, size=FONT_SMALL,
                  bold=True, center=True)
        goals_y = 220
        total_w = len(self.goals) * 260 + (len(self.goals)-1)*20
        start_x = (SCREEN_WIDTH - total_w) // 2
        for i, g in enumerate(self.goals):
            x = start_x + i * 280
            selected = self.selected_goal == g['id']
            rect = pygame.Rect(x, goals_y, 260, 110)
            hovered = rect.collidepoint(cx, cy)
            border = g['color'] if selected else (220, 220, 225)
            bg = (240, 248, 255) if selected else (255, 255, 255)
            draw_shadow(self.screen, (x, goals_y, 260, 110), CORNER_RADIUS)
            draw_rounded_rect(self.screen, bg, (x, goals_y, 260, 110), CORNER_RADIUS)
            if selected:
                pygame.draw.rect(self.screen, g['color'],
                                 (x, goals_y, 260, 110), 3, border_radius=CORNER_RADIUS)
            draw_text(self.screen, g['icon'], x + 130, goals_y + 20,
                      size=FONT_LARGE, color=g['color'], bold=True, center=True)
            draw_text(self.screen, g['label'], x + 130, goals_y + 68,
                      size=FONT_SMALL, bold=True, center=True)

        # Activity level
        draw_text(self.screen, "Activity level?",
                  SCREEN_WIDTH // 2, 360, size=FONT_SMALL, bold=True, center=True)
        act_y = 390
        total_aw = len(self.activities) * 210 + (len(self.activities)-1)*16
        start_ax = (SCREEN_WIDTH - total_aw) // 2
        for i, a in enumerate(self.activities):
            x = start_ax + i * 226
            selected = self.selected_activity == a['id']
            hovered = pygame.Rect(x, act_y, 210, 80).collidepoint(cx, cy)
            bg = (240, 248, 255) if selected else (255, 255, 255)
            draw_shadow(self.screen, (x, act_y, 210, 80), CORNER_RADIUS)
            draw_rounded_rect(self.screen, bg, (x, act_y, 210, 80), CORNER_RADIUS)
            if selected:
                pygame.draw.rect(self.screen, COLOR_ACCENT,
                                 (x, act_y, 210, 80), 3, border_radius=CORNER_RADIUS)
            draw_text(self.screen, a['label'], x + 105, act_y + 14,
                      size=FONT_SMALL, bold=True, center=True)
            draw_text(self.screen, a['desc'], x + 105, act_y + 48,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)

        # Profile note
        has_stats = all([self.profile.get('age'), self.profile.get('height_cm'),
                         self.profile.get('weight_kg')])
        if not has_stats:
            draw_text(self.screen,
                      "⚠  No body stats on profile — plan will use defaults",
                      SCREEN_WIDTH // 2, 500, size=FONT_TINY,
                      color=(255, 149, 0), center=True)

        # Generate button
        ready = self.selected_goal and self.selected_activity
        btn_color = COLOR_ACCENT if ready else (180, 180, 185)
        self._generate_btn.color = btn_color
        self._generate_btn.draw(self.screen,
                                self._generate_btn.is_hovered(cx, cy) and ready)

    def _draw_plan(self, cx, cy):
        if not self.plan:
            return
        p = self.plan

        draw_text(self.screen, f"Your {p['goal_label']} Plan",
                  SCREEN_WIDTH // 2, 90, size=FONT_LARGE, bold=True, center=True)
        draw_text(self.screen, f"Target: {p['target_cal']} kcal / day  ·  TDEE: {p['tdee']} kcal",
                  SCREEN_WIDTH // 2, 148, size=FONT_SMALL,
                  color=COLOR_TEXT_SECONDARY, center=True)

        # Macro summary pills
        t = p['totals']
        macros = [
            (f"{t['calories']} kcal", "Calories", (255, 59, 48)),
            (f"{t['protein']}g", "Protein", (0, 122, 255)),
            (f"{t['carbs']}g", "Carbs", (255, 149, 0)),
            (f"{t['fat']}g", "Fat", (52, 199, 89)),
        ]
        macro_w = 200
        total_mw = len(macros) * macro_w + (len(macros)-1) * 20
        macro_x = (SCREEN_WIDTH - total_mw) // 2
        macro_y = 186
        for i, (val, label, color) in enumerate(macros):
            x = macro_x + i * (macro_w + 20)
            draw_shadow(self.screen, (x, macro_y, macro_w, 80), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255, 255, 255), (x, macro_y, macro_w, 80), CORNER_RADIUS)
            draw_rounded_rect(self.screen, color, (x, macro_y, macro_w, 6), 3)
            draw_text(self.screen, val, x + macro_w//2, macro_y + 16,
                      size=FONT_MEDIUM, bold=True, color=color, center=True)
            draw_text(self.screen, label, x + macro_w//2, macro_y + 52,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY, center=True)

        # Meal timeline
        meal_order = ["breakfast", "snack1", "lunch", "snack2", "dinner"]
        meal_labels = {"breakfast": "Breakfast", "snack1": "Morning Snack",
                       "lunch": "Lunch", "snack2": "Afternoon Snack", "dinner": "Dinner"}
        meal_times = {"breakfast": "7:00 AM", "snack1": "10:00 AM",
                      "lunch": "1:00 PM", "snack2": "4:00 PM", "dinner": "7:30 PM"}
        meal_icons = {"breakfast": "☀", "snack1": "◦", "lunch": "◑",
                      "snack2": "◦", "dinner": "☾"}

        meals = p['meals']
        meal_y = 300
        left_col = 80
        # Two columns of meal cards, leaving the right side free for the tips
        # panel (they used to run under it). Read left→right, top→bottom.
        tips_w = 300
        gap = 20
        card_w = (SCREEN_WIDTH - left_col - 40 - tips_w - 40 - gap) // 2
        for i, key in enumerate(meal_order):
            meal = meals[key]
            x = left_col + (i % 2) * (card_w + gap)
            y = meal_y + (i // 2) * 115
            draw_shadow(self.screen, (x, y, card_w, 100), CORNER_RADIUS)
            draw_rounded_rect(self.screen, (255, 255, 255), (x, y, card_w, 100), CORNER_RADIUS)

            draw_text(self.screen, meal_icons[key], x + 20, y + 16,
                      size=FONT_SMALL, color=COLOR_ACCENT)
            draw_text(self.screen, meal_labels[key], x + 52, y + 14,
                      size=FONT_TINY, bold=True, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, meal_times[key], x + card_w - 80, y + 14,
                      size=FONT_TINY, color=COLOR_TEXT_SECONDARY)
            draw_text(self.screen, meal['name'], x + 20, y + 44,
                      size=FONT_SMALL, bold=True)
            draw_text(self.screen, f"{meal['cal']} kcal  ·  P:{meal['protein']}g  C:{meal['carbs']}g  F:{meal['fat']}g",
                      x + 20, y + 74, size=FONT_TINY, color=COLOR_TEXT_SECONDARY)

        # Tips sidebar — on far right if space
        tip_x = SCREEN_WIDTH - 340
        tip_y = 300
        draw_text(self.screen, "💡 Tips", tip_x, tip_y, size=FONT_SMALL, bold=True)
        for i, tip in enumerate(p['tips']):
            draw_rounded_rect(self.screen, (245, 248, 252),
                              (tip_x, tip_y + 36 + i*68, 300, 58), 10)
            draw_text_wrapped(self.screen, f"• {tip}", tip_x + 12,
                              tip_y + 46 + i*68, 276, size=FONT_TINY)

        draw_rounded_rect(self.screen, (230, 248, 255),
                          (tip_x, tip_y + 36 + len(p['tips'])*68, 300, 58), 10)
        draw_text_wrapped(self.screen, f"💧 {p['water_tip']}", tip_x + 12,
                          tip_y + 46 + len(p['tips'])*68, 276,
                          size=FONT_TINY, color=(0, 100, 160))

        self._regen_btn.draw(self.screen, self._regen_btn.is_hovered(cx, cy))

    def release(self):
        pass
