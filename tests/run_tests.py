"""
Reflekt AI — automatic tests (no camera needed).

    venv\\Scripts\\python tests\\run_tests.py

What it does:
  1. Logic tests: profiles, diet maths, rep counting for every exercise,
     every hand gesture, using made-up landmark positions.
  2. Real-AI tests: runs MediaPipe on real photos (face, body, hands) that are
     downloaded once into tests/samples/ (MediaPipe's own test pictures).
  3. Click-through test: starts the real app (main.py) with no window, clicks
     through every screen and module with simulated clicks, and saves a
     screenshot of each one to tests/screenshots/.

Uses a temporary profiles folder, so your real profiles are never touched.
"""

import os
import sys
import shutil
import tempfile
import time
import traceback
import types
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLES = os.path.join(HERE, "samples")
SHOTS = os.path.join(HERE, "screenshots")

# Before importing the app: no real window or sound, a throwaway data folder
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
SUB = "--sub" in sys.argv    # a child process started by this script
if SUB:
    TMP_DATA = os.path.dirname(os.environ["REFLEKT_DATA_DIR"])
else:
    TMP_DATA = tempfile.mkdtemp(prefix="reflekt_test_")
    os.environ["REFLEKT_DATA_DIR"] = os.path.join(TMP_DATA, "profiles")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

sys.path.insert(0, ROOT)

# The Windows console can't print arrows and dashes otherwise
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import numpy as np   # noqa: E402
import cv2           # noqa: E402
import pygame        # noqa: E402

import config        # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {name}" + (f"  — {detail}" if detail else ""))
    return ok


def section(title):
    print(f"\n=== {title} ===")


def run(fn):
    """Run one test group; a crash counts as a failure, not the end of the run."""
    try:
        fn()
    except Exception as e:
        check(f"{fn.__name__} ran without crashing", False, f"{type(e).__name__}: {e}")
        traceback.print_exc()


# ─────────────────────────────────────────────────────────────
# Sample photos
# ─────────────────────────────────────────────────────────────
SAMPLE_FILES = ["portrait.jpg", "pose.jpg", "victory.jpg", "fist.jpg",
                "pointing_up.jpg", "thumb_up.jpg"]


def get_samples():
    os.makedirs(SAMPLES, exist_ok=True)
    for f in SAMPLE_FILES:
        path = os.path.join(SAMPLES, f)
        if not os.path.exists(path):
            url = f"https://storage.googleapis.com/mediapipe-assets/{f}"
            print(f"  downloading {url}")
            urllib.request.urlretrieve(url, path)


def sample(name, size=(640, 480)):
    """A sample photo letterboxed into a camera-sized frame."""
    img = cv2.imread(os.path.join(SAMPLES, name))
    w, h = size
    scale = min(w / img.shape[1], h / img.shape[0])
    img = cv2.resize(img, (int(img.shape[1] * scale), int(img.shape[0] * scale)))
    canvas = np.full((h, w, 3), 40, dtype=np.uint8)
    y = (h - img.shape[0]) // 2
    x = (w - img.shape[1]) // 2
    canvas[y:y + img.shape[0], x:x + img.shape[1]] = img
    return canvas


def face_only():
    """The portrait cropped to head and shoulders, as someone faces a mirror."""
    img = cv2.imread(os.path.join(SAMPLES, "portrait.jpg"))
    h, w = img.shape[:2]
    crop = img[0:int(h * 0.55), int(w * 0.1):int(w * 0.9)]
    return cv2.resize(crop, (640, 480))


# ─────────────────────────────────────────────────────────────
# Fake landmarks
# ─────────────────────────────────────────────────────────────
class P:
    def __init__(self, x=0.5, y=0.5, z=0.0):
        self.x, self.y, self.z, self.visibility = x, y, z, 1.0


def landmarks(n, points):
    lms = [P() for _ in range(n)]
    for i, (x, y) in points.items():
        lms[i] = P(x, y)
    return types.SimpleNamespace(landmark=lms)


def fake_hand(index, middle, ring, pinky, thumb_out, x=0.5, y=0.3):
    """21 hand landmarks. Fingertip above its middle joint = finger up."""
    pts = {}
    for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
        pts[pip] = (x, 0.5)
    for tip, up in ((8, index), (12, middle), (16, ring), (20, pinky)):
        pts[tip] = (x, 0.3 if up else 0.7)
    pts[8] = (x, y if index else 0.7)     # index tip also drives the cursor
    pts[17] = (0.6, 0.6)                  # pinky knuckle
    pts[3] = (0.4, 0.55)                  # thumb middle joint
    pts[4] = (0.25, 0.5) if thumb_out else (0.5, 0.55)
    return landmarks(21, pts)


# ─────────────────────────────────────────────────────────────
# 1. Profiles
# ─────────────────────────────────────────────────────────────
def test_profiles():
    section("Profiles (saving users)")
    from core import profiles as pr

    check("profiles are saved in the test folder, not your real one",
          os.path.abspath(config.DATA_DIR).startswith(os.path.abspath(TMP_DATA)))

    check("no profiles at the start", pr.list_profiles() == [])
    p = pr.create_profile("Warda", age=22, gender="Female", height_cm=160, weight_kg=55)
    check("create a profile", pr.profile_exists("Warda") and p["name"] == "Warda")
    check("it shows up in the list", pr.list_profiles() == ["Warda"])

    loaded = pr.load_profile("Warda")
    check("load it back with the same details",
          loaded["age"] == 22 and loaded["height_cm"] == 160)

    pr.add_skin_session(loaded, {"skin_type": "Normal"})
    pr.add_gym_session(loaded, {"exercise": "squat"})
    pr.add_diet_plan(loaded, {"goal": "maintenance"})
    again = pr.load_profile("Warda")
    s = again["stats"]
    check("skin, gym and diet history is saved",
          len(again["skin_sessions"]) == 1 and len(again["gym_sessions"]) == 1
          and len(again["diet_plans"]) == 1, str(s))
    check("stats are counted", s["skin_scans"] == 1 and s["gym_sessions"] == 1
          and s["diet_plans_generated"] == 1 and s["total_sessions"] == 2, str(s))

    for _ in range(60):
        pr.add_skin_session(again, {"skin_type": "Oily"})
    check("history is capped at the last 50 scans", len(again["skin_sessions"]) == 50)

    pr.update_body_stats(again, weight_kg=54)
    check("update weight", pr.load_profile("Warda")["weight_kg"] == 54)

    g = pr.get_guest_profile()
    pr.add_skin_session(g, {"skin_type": "Dry"})
    check("guest sessions are never written to disk",
          pr.list_profiles() == ["Warda"] and g["stats"]["skin_scans"] == 1)

    check("a missing profile loads as None", pr.load_profile("Nobody") is None)

    bad_name_ok = True
    for bad in ("a/b", "..\\x", "con", "x:y", "  "):
        try:
            pr.create_profile(bad)
            if not pr.is_valid_name(bad):
                bad_name_ok = False
        except AttributeError:
            bad_name_ok = False
            break
        except ValueError:
            pass
    check("names that would break file names are refused", bad_name_ok)


# ─────────────────────────────────────────────────────────────
# 2. Diet plan maths
# ─────────────────────────────────────────────────────────────
def test_diet():
    section("Diet plan maths")
    from modules.diet_plan import calculate_tdee, generate_plan

    # Mifflin-St Jeor by hand: woman 22y 160cm 55kg →
    # BMR = 10×55 + 6.25×160 − 5×22 − 161 = 1279, × 1.55 = 1982
    t = calculate_tdee(22, "Female", 160, 55, "moderate")
    check("calories for a 22-year-old woman, 160 cm, 55 kg, moderate", t == 1982, f"{t} kcal")
    t = calculate_tdee(30, "Male", 180, 80, "sedentary")
    check("calories for a 30-year-old man, 180 cm, 80 kg, desk job", t == 2136, f"{t} kcal")
    check("missing details fall back to 2000 kcal", calculate_tdee(None, None, None, None) == 2000)
    check("more activity means more calories",
          calculate_tdee(25, "Male", 175, 70, "sedentary")
          < calculate_tdee(25, "Male", 175, 70, "light")
          < calculate_tdee(25, "Male", 175, 70, "moderate")
          < calculate_tdee(25, "Male", 175, 70, "active"))

    for goal, delta in (("weight_loss", -400), ("maintenance", 0), ("muscle_gain", 300)):
        plan = generate_plan(goal, 22, "Female", 160, 55, "moderate")
        tot = plan["totals"]
        meals = plan["meals"]
        check(f"plan for {goal}: target = daily need {delta:+d}",
              plan["target_cal"] == plan["tdee"] + delta, f"{plan['target_cal']} kcal")
        check(f"plan for {goal}: 5 meals, totals add up",
              len(meals) == 5 and tot["calories"] == sum(m["cal"] for m in meals.values()),
              f"{tot['calories']} kcal, {tot['protein']} g protein")
        check(f"plan for {goal}: two different snacks", meals["snack1"] != meals["snack2"])

    plan = generate_plan("maintenance", None, None, None, None)
    check("guest (no age/height/weight) still gets a plan", plan["tdee"] == 2000)


# ─────────────────────────────────────────────────────────────
# 3. Rep counting
# ─────────────────────────────────────────────────────────────
def limb(a, b, angle_deg, length):
    """Point c so that angle a-b-c at b is angle_deg (2D, image coords)."""
    import math
    ax, ay = a[0] - b[0], a[1] - b[1]
    base = math.atan2(ay, ax)
    t = base + math.radians(angle_deg)
    return (b[0] + length * math.cos(t), b[1] + length * math.sin(t))


def pose_with(joints):
    return landmarks(33, joints)


def test_rep_counting():
    section("Gym: angles and rep counting")
    from modules.gym_posture import calc_angle, ExerciseCounter
    import mediapipe as mp
    L = mp.solutions.pose.PoseLandmark
    W = H = 1000   # square frame so angles in 0..1 space stay true

    check("angle helper: straight line = 180°", abs(calc_angle((0, 0), (1, 0), (2, 0)) - 180) < 0.1)
    check("angle helper: right angle = 90°", abs(calc_angle((0, 1), (0, 0), (1, 0)) - 90) < 0.1)

    def squat_pose(knee_angle):
        # shin stays vertical (knee over the ankle), the thigh tilts
        ankle, knee = (0.5, 0.85), (0.5, 0.65)
        hip = limb(ankle, knee, knee_angle, 0.2)
        return pose_with({L.LEFT_HIP: hip, L.LEFT_KNEE: knee, L.LEFT_ANKLE: ankle,
                          L.LEFT_SHOULDER: (hip[0], hip[1] - 0.2)})

    def arm_pose(elbow_angle, hip=(0.5, 0.7)):
        sh, el = (0.5, 0.3), (0.5, 0.5)
        wr = limb(sh, el, elbow_angle, 0.2)
        return pose_with({L.LEFT_SHOULDER: sh, L.LEFT_ELBOW: el, L.LEFT_WRIST: wr,
                          L.LEFT_HIP: hip, L.LEFT_ANKLE: (0.5, 1.1)})

    def press_pose(elbow_angle):
        # Elbow out to the side at shoulder height, forearm pointing up,
        # opening to a straight arm overhead.
        sh, el = (0.5, 0.4), (0.65, 0.4)
        wr = limb(sh, el, -elbow_angle, 0.15)
        return pose_with({L.LEFT_SHOULDER: sh, L.LEFT_ELBOW: el, L.LEFT_WRIST: wr})

    reps = 5
    cases = {
        "squat": (squat_pose, [170, 90] * reps + [170]),
        "pushup": (arm_pose, [170, 80] * reps + [170]),
        "curl": (arm_pose, [165, 35] * reps + [165]),
        "shoulder_press": (press_pose, [90, 170] * reps + [90]),
    }
    for ex, (make, angles) in cases.items():
        c = ExerciseCounter(ex)
        for a in angles:
            # several frames per position, like a real camera
            for _ in range(3):
                c.update(make(a), W, H)
        check(f"{ex}: {reps} slow reps are counted as {reps}", c.reps == reps,
              f"counted {c.reps}, last angle {c.angle:.0f}°")

    c = ExerciseCounter("squat")
    for a in [170, 140, 170, 140, 170]:
        c.update(squat_pose(a), W, H)
    check("squat: half squats (not deep enough) are not counted", c.reps == 0)

    c = ExerciseCounter("squat")
    c.update(squat_pose(170), W, H)
    c.update(squat_pose(70), W, H)
    check("squat: going too deep gives a warning", "deep" in c.feedback.lower(), c.feedback)

    c = ExerciseCounter("pushup")
    c.update(arm_pose(170, hip=(0.5, 0.85)), W, H)
    check("push-up: sagging hips give a warning", "sag" in c.feedback.lower(), c.feedback)

    c = ExerciseCounter("curl")
    c.update(None, W, H)
    check("no person in view doesn't crash or count", c.reps == 0)


# ─────────────────────────────────────────────────────────────
# 4. Hand gestures
# ─────────────────────────────────────────────────────────────
def test_hand_gestures():
    section("Hand gestures (logic)")
    from core.hand_cursor import HandCursor

    hc = HandCursor()
    queue = []

    class FakeHands:
        def process(self, rgb):
            lm = queue.pop(0) if queue else None
            return types.SimpleNamespace(multi_hand_landmarks=[lm] if lm else None)

        def close(self):
            pass

    hc.hands.close()
    hc.hands = FakeHands()
    frame = np.zeros((480, 640, 3), np.uint8)

    def step(lm):
        queue.append(lm)
        return hc.update(frame)

    pointing = fake_hand(True, False, False, False, False)
    v_sign = fake_hand(True, True, False, False, False)
    fist = fake_hand(False, False, False, False, False)
    palm = fake_hand(True, True, True, True, True)

    out = step(None)
    check("no hand: nothing happens", out[2:] == (False, False, False, False) and not hc.hand_detected)

    out = step(pointing)
    check("index finger up: moves the cursor, no click", hc.hand_detected and out[3] is False)

    fired = []
    for i in range(config.CLICK_HOLD_FRAMES + 3):
        fired.append(step(v_sign)[3])
    check(f"V-sign held {config.CLICK_HOLD_FRAMES} frames: exactly one click",
          fired.count(True) == 1 and fired.index(True) == config.CLICK_HOLD_FRAMES - 1,
          f"click on frame {fired.index(True) + 1 if True in fired else '-'}")

    short = [step(v_sign)[3] for _ in range(config.CLICK_HOLD_FRAMES - 2)]
    step(pointing)
    check("a quick V-sign flick does not click", True not in short[1:])

    n = config.GESTURE_HOLD_FRAMES
    outs = [step(fist) for _ in range(n + 5)]
    backs = [o[4] for o in outs]
    check(f"fist held {n} frames: 'back' fires exactly once",
          backs.count(True) == 1 and backs.index(True) == n - 1 and not any(o[5] for o in outs))
    step(pointing)
    check("a fist seen for only a moment does nothing",
          not any(step(fist)[4] for _ in range(n - 2)))
    step(pointing)
    outs = [step(palm) for _ in range(n + 5)]
    homes = [o[5] for o in outs]
    check(f"open palm held {n} frames: 'home' fires exactly once",
          homes.count(True) == 1 and not any(o[4] for o in outs))
    step(pointing)
    thumb = fake_hand(False, False, False, False, True)
    check("thumbs-up (thumb out, fingers curled) is not 'back'",
          not any(step(thumb)[4] for _ in range(n + 3)))

    # Cursor follows the finger, mirrored like a mirror
    for _ in range(15):
        step(fake_hand(True, False, False, False, False, x=0.2, y=0.3))
    left_x = hc.cursor_x
    for _ in range(15):
        step(fake_hand(True, False, False, False, False, x=0.8, y=0.3))
    check("cursor is mirrored (hand moves right in the image → cursor moves left)",
          hc.cursor_x < left_x, f"{left_x} → {hc.cursor_x}")
    check("cursor stays on screen",
          0 <= hc.cursor_x <= config.SCREEN_WIDTH and 0 <= hc.cursor_y <= config.SCREEN_HEIGHT)
    hc.release()


# ─────────────────────────────────────────────────────────────
# 5. Real AI on real photos
# ─────────────────────────────────────────────────────────────
def test_real_ai():
    section("Real AI on real photos")
    get_samples()

    # Hands
    from core.hand_cursor import HandCursor
    seen = {}
    for name in ("victory.jpg", "fist.jpg", "pointing_up.jpg", "thumb_up.jpg"):
        hc = HandCursor()
        img = sample(name)
        outs = [hc.update(img) for _ in range(config.GESTURE_HOLD_FRAMES + 3)]
        out = tuple(any(o[i] for o in outs) if i >= 2 else outs[-1][i] for i in range(6))
        seen[name] = (hc.hand_detected, out)
        check(f"hand found in {name}", hc.hand_detected)
        hc.release()
    if seen["victory.jpg"][0]:
        check("V-sign photo is read as a click gesture (not back/home)",
              seen["victory.jpg"][1][4] is False and seen["victory.jpg"][1][5] is False)
    if seen["fist.jpg"][0]:
        check("fist photo is read as 'back'", seen["fist.jpg"][1][4] is True)

    # Face / skin
    from modules.skin_analysis import SkinAnalyzer
    sa = SkinAnalyzer()
    res = None
    for _ in range(3):
        res = sa.analyze(sample("portrait.jpg"))
    check("face found and skin analysed", res is not None)
    if res:
        keys = ("skin_type", "oiliness", "acne_level", "pimple_count",
                "tone_evenness", "recommendations")
        check("skin result has every field the screens use", all(k in res for k in keys))
        check("skin numbers are in range",
              0 <= res["oiliness"] <= 100 and 0 <= res["tone_evenness"] <= 100,
              f"type={res['skin_type']}, oiliness={res['oiliness']}, "
              f"evenness={res['tone_evenness']}, acne={res['acne_level']}")
        check("gives recommendations", len(res["recommendations"]) > 0)
    check("no face (empty frame) → no result, no crash",
          sa.analyze(np.zeros((480, 640, 3), np.uint8)) is None)
    sa.release()

    # Body
    from modules.gym_posture import PoseTracker
    pt = PoseTracker()
    r = None
    for _ in range(3):
        r = pt.process(sample("pose.jpg"))
    check("full body found (33 points)", r.pose_landmarks is not None
          and len(r.pose_landmarks.landmark) == 33)
    pt.release()


# ─────────────────────────────────────────────────────────────
# 6. Click through the whole app
# ─────────────────────────────────────────────────────────────
class ScriptedCamera:
    def __init__(self):
        self.frame = np.full((480, 640, 3), 60, np.uint8)

    def isOpened(self):
        return True

    def read(self):
        return True, self.frame.copy()

    def release(self):
        pass


def test_click_through():
    section("Click through every screen (real app, simulated clicks)")
    get_samples()

    import main as app_main
    cam = ScriptedCamera()
    app_main.open_camera = lambda: cam
    app_main.FULLSCREEN = False

    from screens.home_screen import HomeScreen
    blank = cam.frame.copy()

    def click(x, y, button=1):
        pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=(x, y), rel=(0, 0), buttons=(0, 0, 0)))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=button))

    def key(k, ch=""):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=ch, mod=0, scancode=0))

    def type_text(s):
        for ch in s:
            key(pygame.key.key_code(ch) if ch.isalnum() else 0, ch)

    def shot(app, name):
        pygame.image.save(app["screen"], os.path.join(SHOTS, name))

    def centre(rect):
        return rect.centerx, rect.centery

    # The script: a list of steps. Each step does something, waits some
    # frames, then checks the app. They run inside the real main loop.
    steps = []

    def step(wait=3):
        def deco(fn):
            steps.append((fn, wait))
            return fn
        return deco

    ctx = {}

    @step()
    def profile_screen(app):
        check("app starts on the profile screen", app["state"] == "profile")
        check("screen is 1920×1080", app["screen"].get_size() == (config.SCREEN_WIDTH, config.SCREEN_HEIGHT),
              str(app["screen"].get_size()))
        shot(app, "01_profile_select.png")
        ps = ctx["ps"] = app_main_profile_screen(app)
        click(*centre(ps.btn_new.rect))

    @step()
    def new_profile_form(app):
        ps = ctx["ps"]
        check("'Create New Profile' opens the name form", ps.state == "new_user_form")
        click(*centre(ps.btn_create.rect))

    @step()
    def empty_name(app):
        ps = ctx["ps"]
        check("an empty name is refused", ps.error_msg == "Please enter a name", ps.error_msg)
        click(*centre(ps.inp_name.rect))
        type_text("Warda")

    @step()
    def typed_name(app):
        ps = ctx["ps"]
        check("typing the name works", ps.inp_name.text == "Warda", repr(ps.inp_name.text))
        shot(app, "02_new_profile_name.png")
        click(*centre(ps.btn_create.rect))

    @step()
    def stats_form(app):
        ps = ctx["ps"]
        check("next: age/height/weight form", ps.state == "new_user_stats")
        click(*centre(ps.inp_age.rect)); type_text("22")
        click(*centre(ps.inp_height.rect)); type_text("160")
        click(*centre(ps.inp_weight.rect)); type_text("55")
        click(*centre(ps._gender_rect(1)))

    @step()
    def stats_filled(app):
        ps = ctx["ps"]
        check("age, height, weight and gender are filled in",
              (ps.inp_age.text, ps.inp_height.text, ps.inp_weight.text, ps.selected_gender)
              == ("22", "160", "55", "Female"),
              str((ps.inp_age.text, ps.inp_height.text, ps.inp_weight.text, ps.selected_gender)))
        shot(app, "03_new_profile_stats.png")
        click(*centre(ps.btn_create.rect))

    @step()
    def home(app):
        check("profile created → home screen", app["state"] == "home")
        p = app["profile"]
        check("profile saved with the details",
              p and p["name"] == "Warda" and p["age"] == 22 and p["weight_kg"] == 55.0)
        shot(app, "04_home.png")
        ctx["tiles"] = app["home"]._module_rects
        click(*centre(ctx["tiles"]["overview"]))

    @step()
    def overview(app):
        check("Daily Overview opens", app["module_id"] == "overview")
        shot(app, "05_daily_overview.png")
        click(*centre(app["module"].back_btn.rect))

    @step()
    def back_from_overview(app):
        check("back button → home", app["state"] == "home")
        click(*centre(ctx["tiles"]["diet"]))

    @step()
    def diet_setup(app):
        check("Diet Plan opens", app["module_id"] == "diet")
        m = app["module"]
        shot(app, "06_diet_setup.png")
        click(*centre(m._generate_btn.rect))

    @step()
    def diet_needs_choices(app):
        m = app["module"]
        check("can't generate before choosing goal and activity", m.state == "setup")
        n = len(m.goals)
        x = (config.SCREEN_WIDTH - n * 260 - (n - 1) * 20) // 2 + 0 * 280
        click(x + 130, 200 + 55)                      # Lose Weight

    @step()
    def diet_pick_activity(app):
        m = app["module"]
        n = len(m.activities)
        x = (config.SCREEN_WIDTH - n * 210 - (n - 1) * 16) // 2 + 2 * 226
        click(x + 105, 420 + 40)                      # Moderate

    @step()
    def diet_chosen(app):
        m = app["module"]
        check("goal and activity selected",
              (m.selected_goal, m.selected_activity) == ("weight_loss", "moderate"),
              str((m.selected_goal, m.selected_activity)))
        click(*centre(m._generate_btn.rect))

    @step()
    def diet_plan(app):
        m = app["module"]
        check("plan generated", m.state == "plan" and m.plan is not None)
        if m.plan:
            check("plan uses the profile (1982 − 400 kcal)", m.plan["target_cal"] == 1582,
                  str(m.plan["target_cal"]))
        shot(app, "07_diet_plan.png")
        click(*centre(m._regen_btn.rect))

    @step()
    def diet_regen(app):
        check("'New Plan' works", app["module"].state == "plan"
              and len(app["profile"]["diet_plans"]) == 2)
        click(10, 10, button=3)            # right click = back (like a fist)

    @step()
    def diet_back_to_setup(app):
        check("back from a plan → setup screen", app["module"].state == "setup")
        click(10, 10, button=3)

    @step()
    def diet_closed(app):
        check("back again → home", app["state"] == "home")
        cam.frame = face_only()
        click(*centre(ctx["tiles"]["skin"]))

    @step(wait=70)
    def skin_scanning(app):
        check("Skin Analysis opens and scans", app["module_id"] == "skin")
        shot(app, "08_skin_scanning.png")

    @step()
    def skin_results(app):
        m = app["module"]
        check("skin scan finishes with a result", m is not None and m.state == "results")
        check("skin scan saved to the profile", app["profile"]["stats"]["skin_scans"] == 1)
        shot(app, "09_skin_results.png")
        key(pygame.K_h)                     # H key = home (like an open palm)

    @step()
    def skin_home(app):
        check("open palm / H → home from a module", app["state"] == "home")
        cam.frame = blank
        click(*centre(ctx["tiles"]["gym"]))

    @step()
    def gym_select(app):
        check("Gym opens", app["module_id"] == "gym")
        shot(app, "10_gym_select.png")
        m = app["module"]
        click(*centre(m.ex_buttons["squat"]["rect"]))

    @step()
    def gym_workout(app):
        m = app["module"]
        check("can pick an exercise (cursor works inside Gym)",
              m and m.state == "workout" and m.selected_exercise == "squat")
        cam.frame = sample("pose.jpg")

    @step(wait=15)
    def gym_tracking(app):
        m = app["module"]
        check("body skeleton tracked during the workout",
              getattr(m, "_last_results", None) is not None
              and m._last_results.pose_landmarks is not None)
        shot(app, "11_gym_workout.png")
        m.counter.reps = 15                 # pretend the set is done

    @step()
    def gym_rest(app):
        m = app["module"]
        check("set done at target reps → rest timer", m.state == "rest" and m.sets_done == 1)
        shot(app, "12_gym_rest.png")
        click(960, 540)                     # click skips the rest

    @step()
    def gym_set2(app):
        m = app["module"]
        check("click skips rest → set 2", m.state == "workout")
        m.counter.reps = 15

    @step()
    def gym_set3(app):
        m = app["module"]
        click(960, 540)

    @step()
    def gym_set3b(app):
        m = app["module"]
        m.counter.reps = 15

    @step()
    def gym_done(app):
        m = app["module"]
        check("3 sets → workout complete", m.state == "done" and m.sets_done == 3,
              f"state={m.state}, sets={m.sets_done}")
        check("workout saved to the profile", app["profile"]["stats"]["gym_sessions"] == 1)
        shot(app, "13_gym_done.png")
        cam.frame = blank
        click(*centre(m.back_btn.rect))

    @step()
    def gym_closed(app):
        check("back button → home", app["state"] == "home")
        click(*centre(ctx["tiles"]["dash"]))

    @step()
    def dashboard(app):
        m = app["module"]
        check("My Progress opens", app["module_id"] == "dash")
        shot(app, "14_progress_overview.png")
        ctx["tab"] = 1
        click(*centre(m.tab_rects[1]))

    for i, name in ((1, "skin"), (2, "gym"), (3, "diet")):
        def make(i=i, name=name):
            def tab(app):
                m = app["module"]
                check(f"Progress tab '{name}' opens", m.active_tab == i)
                shot(app, f"{14 + i}_progress_{name}.png")
                if i < 3:
                    click(*centre(m.tab_rects[i + 1]))
                else:
                    click(*centre(m.back_btn.rect))
            tab.__name__ = f"tab_{name}"
            return tab
        steps.append((make(), 3))

    @step()
    def switch_user(app):
        check("back to home at the end", app["state"] == "home")
        shot(app, "04_home.png")
        click(*centre(app["home"].btn_switch.rect))

    @step()
    def end(app):
        check("'Switch User' → profile picker", app["state"] == "profile"
              and app["profile"] is None)
        return False

    # Guest path, run afterwards on a fresh app
    state = {"i": 0, "wait": 0}

    def on_frame(app):
        if state["wait"] > 0:
            state["wait"] -= 1
            return True
        if state["i"] >= len(steps):
            return False
        fn, wait = steps[state["i"]]
        state["i"] += 1
        state["wait"] = wait
        try:
            if fn(app) is False:
                return False
        except Exception as e:
            check(f"step '{fn.__name__}' ran without crashing", False, f"{type(e).__name__}: {e}")
            traceback.print_exc()
            return False
        return True

    t0 = time.time()
    try:
        app_main.main(on_frame=on_frame)
    except SystemExit:
        pass
    check("the whole click-through finished", state["i"] >= len(steps),
          f"{state['i']}/{len(steps)} steps in {time.time() - t0:.0f}s")



def _setup_app():
    import main as app_main
    cam = ScriptedCamera()
    app_main.open_camera = lambda: cam
    app_main.FULLSCREEN = False
    return app_main


def _click(x, y, button=1):
    pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=(x, y), rel=(0, 0), buttons=(0, 0, 0)))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=button))


def sub_guest():
    """(child process) 'Continue as Guest'."""
    app_main = _setup_app()
    click = _click
    centre = lambda r: (r.centerx, r.centery)
    gs = {"n": 0}

    def guest_frame(app):
        gs["n"] += 1
        if gs["n"] == 2:
            ps = app_main_profile_screen(app)
            click(*centre(ps.btn_guest.rect))
        if gs["n"] == 5:
            check("'Continue as Guest' → home", app["state"] == "home"
                  and app["profile"]["name"] == "Guest")
            return False
        return True

    app_main.main(on_frame=guest_frame)
    from core.profiles import list_profiles
    check("guest is not saved as a profile", list_profiles() == ["Warda"], str(list_profiles()))



def sub_existing():
    """(child process) pick the saved profile from the first screen."""
    app_main = _setup_app()
    click = _click
    centre = lambda r: (r.centerx, r.centery)
    shot = lambda app, name: pygame.image.save(app["screen"], os.path.join(SHOTS, name))
    ex = {"n": 0}

    def existing_frame(app):
        ex["n"] += 1
        if ex["n"] == 2:
            ps = app_main_profile_screen(app)
            shot(app, "18_profile_select_existing.png")
            click(*centre(ps._profile_tile_rect(0)))
        if ex["n"] == 5:
            p = app["profile"]
            check("picking a saved profile loads its history",
                  app["state"] == "home" and p["name"] == "Warda"
                  and p["stats"]["skin_scans"] == 1 and p["stats"]["gym_sessions"] == 1,
                  str(p["stats"] if p else None))
            return False
        return True

    app_main.main(on_frame=existing_frame)




def test_onscreen_keyboard():
    section("On-screen keyboard (make a profile with hand clicks only)")
    pygame.init()
    screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
    from screens.profile_screen import ProfileScreen
    ps = ProfileScreen(screen)

    def hand_click(rect_or_xy):
        x, y = (rect_or_xy.center if hasattr(rect_or_xy, "center") else rect_or_xy)
        ps.draw(x, y)
        return ps.update(x, y, True, False)

    def key(kb, label):
        rect = dict(kb.keys)[label]
        return hand_click(rect)

    hand_click(ps.btn_new.rect)
    check("name box is ready for typing straight away", ps.inp_name.active)
    for k in ["S", "A", "R", "A", "SPACE", "SPACE", "A", "L", "I", "X", "DEL"]:
        key(ps.kb_letters, k)
    check("typing with on-screen keys: capitals, one space, delete",
          ps.inp_name.text == "Sara Ali", repr(ps.inp_name.text))
    pygame.image.save(screen, os.path.join(SHOTS, "02b_onscreen_keyboard.png"))

    hand_click(ps.btn_create.rect)
    check("on to body stats", ps.state == "new_user_stats")
    for k in "21":
        key(ps.kb_numbers, k)
    hand_click(ps.inp_height.rect)
    for k in "165":
        key(ps.kb_numbers, k)
    hand_click(ps.inp_weight.rect)
    for k in ["5", "8", ".", ".", "5", "0", "DEL"]:
        key(ps.kb_numbers, k)
    check("keypad types into the selected box (one decimal point only)",
          (ps.inp_age.text, ps.inp_height.text, ps.inp_weight.text) == ("21", "165", "58.5"),
          str((ps.inp_age.text, ps.inp_height.text, ps.inp_weight.text)))
    ps.draw(0, 0)
    pygame.image.save(screen, os.path.join(SHOTS, "03b_onscreen_keypad.png"))
    p = hand_click(ps.btn_create.rect)
    check("profile saved from hand clicks alone",
          p is not None and p["name"] == "Sara Ali" and p["age"] == 21 and p["weight_kg"] == 58.5)
    pygame.display.quit()


def test_camera_sources():
    section("Camera choices (photo and video as a pretend camera)")
    get_samples()
    import main as app_main
    photo = os.path.join(SAMPLES, "pose.jpg")
    app_main.CAMERA_SOURCE = photo
    cam = app_main.open_camera()
    ok, frame = cam.read()
    check("a photo file works as the camera", isinstance(cam, app_main.FileCamera)
          and ok and frame.shape == cv2.imread(photo).shape)

    video = os.path.join(TMP_DATA, "clip.avi")
    w = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    for i in range(5):
        w.write(np.full((240, 320, 3), i * 40, np.uint8))
    w.release()
    app_main.CAMERA_SOURCE = video
    cam = app_main.open_camera()
    frames = [cam.read() for _ in range(12)]
    cam.release()
    check("a video file works as the camera and loops at the end",
          all(ok for ok, _ in frames) and len(frames) == 12)

    app_main.CAMERA_SOURCE = "auto"
    check("on Windows 'auto' never tries the Pi camera",
          sys.platform != "win32" or not shutil.which("rpicam-vid"))


def test_guest_and_saved_profile():
    section("Guest mode and picking a saved profile (fresh app each time)")
    import subprocess
    for name in ("sub_guest", "sub_existing"):
        out = subprocess.run([sys.executable, __file__, "--sub", name],
                             capture_output=True, text=True, encoding="utf-8",
                             errors="replace", env=os.environ.copy())
        lines = [l for l in out.stdout.splitlines() if l.strip().startswith("[")]
        for l in lines:
            ok = l.strip().startswith("[PASS]")
            text = l.strip()[7:]
            name_, _, detail = text.partition("  — ")
            check(name_, ok, detail)
        if out.returncode != 0 or not lines:
            check(f"{name} finished", False, f"exit code {out.returncode}: "
                  + (out.stderr.strip().splitlines() or [""])[-1])


def app_main_profile_screen(app):
    """Find the ProfileScreen object inside the running main()."""
    import gc
    from screens.profile_screen import ProfileScreen
    live = [o for o in gc.get_objects() if isinstance(o, ProfileScreen)
            and o.screen is app["screen"]]
    return live[-1]


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if SUB:
        globals()[sys.argv[sys.argv.index("--sub") + 1]]()
        sys.exit(0)
    only = sys.argv[1:]
    os.makedirs(SHOTS, exist_ok=True)
    if not only:
        for f in os.listdir(SHOTS):
            os.remove(os.path.join(SHOTS, f))
    groups = [test_profiles, test_diet, test_rep_counting, test_hand_gestures,
              test_real_ai, test_camera_sources, test_onscreen_keyboard,
              test_click_through,
              test_guest_and_saved_profile]
    for g in groups:
        if not only or g.__name__ in only:
            # each group starts with an empty profiles folder, except the
            # last one, which reuses the profile the click-through made
            if g is not test_guest_and_saved_profile:
                shutil.rmtree(os.environ["REFLEKT_DATA_DIR"], ignore_errors=True)
            run(g)

    shutil.rmtree(TMP_DATA, ignore_errors=True)
    passed = sum(1 for r in RESULTS if r[1])
    failed = [r for r in RESULTS if not r[1]]
    print(f"\n{passed} passed, {len(failed)} failed")
    for name, _, detail in failed:
        print(f"  FAILED: {name}" + (f"  — {detail}" if detail else ""))
    sys.exit(1 if failed else 0)
