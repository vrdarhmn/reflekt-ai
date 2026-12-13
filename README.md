# Reflekt AI — Smart Mirror

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Raspberry Pi 5](https://img.shields.io/badge/Raspberry%20Pi-5-C51A4A?logo=raspberrypi&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-hands%20%7C%20face%20%7C%20pose-0097A7)
![Tests](https://img.shields.io/badge/tests-107%20passing-2E7D32)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow)

A smart mirror you control with **hand gestures**. A camera behind a two-way
mirror watches your hand, face and body, and the screen behind the glass gives
you a **skin analysis**, a **workout coach that counts your reps and checks
your form**, a **personal diet plan**, a **daily overview**, and a **progress
dashboard** for each person who uses it.

Everything runs **on the device** (Raspberry Pi 5). No photos or personal data
leave the mirror.

![Home screen](docs/screenshots/home.jpg)

---

## Features

| | |
|---|---|
| **Hand-gesture control** | Point to move the cursor, hold a ✌ V-sign to click, a fist to go back, an open palm to go home. Built on MediaPipe Hands. |
| **Profiles** | Each person has a profile with their body stats and history. Profiles can be made with the on-screen keyboard, no physical keyboard needed. A guest mode saves nothing. |
| **Skin analysis** | MediaPipe Face Mesh finds the face, and only the skin is measured (eyes, eyebrows, lips and hair are cut out). It reports skin type, oiliness, tone evenness and blemishes, with care tips. |
| **Gym & posture** | MediaPipe Pose tracks 33 body points. It counts reps for squats, push-ups, bicep curls and shoulder press, gives form warnings (knees over toes, hips sagging, too deep…), and runs 3 sets with a rest timer. |
| **Diet plan** | Daily calories from the Mifflin-St Jeor formula and the person's activity level, adjusted for the goal (lose weight / stay healthy / build muscle), with 5 meals, macros and tips. Works offline. |
| **Daily overview** | Clock, greeting, quote and tip of the day, wellness goals and all-time stats. |
| **My progress** | History of skin scans, workouts and diet plans, with BMI. |

## Screenshots

These were taken by the automatic tests (see [Testing](#testing)), running the
real app with test photos instead of a camera. Faces are pixelated.

### Profiles and on-screen keyboard

| Who's using the mirror? | Typing a name with hand clicks | Body stats keypad |
|---|---|---|
| ![](docs/screenshots/profile-select.jpg) | ![](docs/screenshots/onscreen-keyboard.jpg) | ![](docs/screenshots/body-stats-keypad.jpg) |

### Skin analysis

| Scanning | Skin report |
|---|---|
| ![](docs/screenshots/skin-scanning.jpg) | ![](docs/screenshots/skin-report.jpg) |

### Gym & posture

| Pick an exercise | Live rep counting with body tracking |
|---|---|
| ![](docs/screenshots/gym-select.jpg) | ![](docs/screenshots/gym-workout.jpg) |

| Rest between sets | Workout complete |
|---|---|
| ![](docs/screenshots/gym-rest.jpg) | ![](docs/screenshots/gym-complete.jpg) |

### Diet plan

| Choose goal and activity | Your plan |
|---|---|
| ![](docs/screenshots/diet-setup.jpg) | ![](docs/screenshots/diet-plan.jpg) |

### Daily overview and progress

| Daily overview | My progress |
|---|---|
| ![](docs/screenshots/daily-overview.jpg) | ![](docs/screenshots/progress-overview.jpg) |

| Skin history | Workout history |
|---|---|
| ![](docs/screenshots/progress-skin.jpg) | ![](docs/screenshots/progress-gym.jpg) |

---

## Controls

| Hand gesture | Mouse (backup) | Keyboard | Does |
|---|---|---|---|
| ☝ Index finger up | Move the mouse | | Move the cursor |
| ✌ Index + middle finger, hold ~¼ s | Left click | | Click |
| ✊ Fist, hold ~½ s | Right click | Backspace (in a module) | Back |
| 🖐 Open palm, hold ~½ s | | H | Home |
| | | F11 / Esc | Fullscreen / quit |

The cursor is mirrored like a real mirror: move your hand right, and the cursor
moves right on the glass in front of you.

## Hardware

- Raspberry Pi 5
- Raspberry Pi Camera (v2 or v3), mounted upside down behind the mirror (the
  app rotates the image)
- A monitor behind a two-way mirror (1920×1080)

## Setup

### On the Raspberry Pi

See **[SETUP.md](SETUP.md)** for the full guide (Python 3.11 with pyenv, the
Pi Camera, running over SSH). In short:

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python main.py
```

### On a Windows or Mac laptop (no Pi needed)

Uses the laptop webcam, in a window that fits your screen.

```powershell
py -3.12 -m venv venv
venv\Scripts\python -m pip install -r requirements-laptop.txt
venv\Scripts\python -m pip install --no-deps -r requirements-laptop-nodeps.txt
venv\Scripts\python main.py
```

No good camera? Use a photo or video as a pretend camera:

```powershell
$env:REFLEKT_CAMERA="C:\path\to\video.mp4"; venv\Scripts\python main.py
```

Settings (screen size, camera, gesture timings, colours) are in
[`config.py`](config.py).

## Testing

```powershell
venv\Scripts\python tests\run_tests.py
```

107 automatic checks, no camera needed:

- **Logic:** saving profiles, the diet maths (checked against hand
  calculations), rep counting for every exercise, every hand gesture, the
  on-screen keyboard.
- **Real AI:** MediaPipe on real photos of hands (V-sign, fist, pointing,
  thumbs-up), a face and a full body.
- **Click-through:** starts the real app without a window and clicks through
  every screen: create a profile, diet plan, skin scan, a full 3-set workout,
  progress, guest mode, switch user. It saves the screenshots above to
  `tests/screenshots/`.

Your real profiles are never touched; the tests use a temporary folder.

## Project structure

```
main.py                  start here: camera, screens, gestures, main loop
config.py                all settings
core/
  hand_cursor.py         hand tracking → cursor, click, back, home
  ui.py                  buttons, cards, text, fonts, on-screen keyboard
  profiles.py            profiles saved as JSON in data/profiles/
screens/
  profile_screen.py      choose / create a profile
  home_screen.py         the module menu
modules/
  skin_analysis.py       face mesh + skin measurements
  gym_posture.py         pose tracking, rep counter, form checks
  diet_plan.py           calorie maths and meal plans
  dashboard.py           my progress
  daily_overview.py      clock, quote, tips, goals
tests/run_tests.py       the automatic tests
test_*.py                Pi camera and hand-tracking checks
```

## Privacy

- All processing happens on the device; nothing is uploaded.
- Profiles (body stats and history) are stored in `data/profiles/`, which is
  kept out of git.
- Guest sessions are never saved.

## Limitations

- The skin analysis uses colour and shape rules, not a trained model, so it
  is a rough guide. Smile lines can still count as blemishes. **It is a
  wellness tool, not a medical diagnosis.**
- Rep counting watches the left side of the body, so face the mirror or turn
  your left side towards it.

## Credits

The original Raspberry Pi version was built by
[Souljad](https://github.com/Souljad/Reflekt-AI-SMART-MIRROR-). This
repository continues it as a final-year project: laptop support, bug fixes,
the on-screen keyboard, switch user, a more accurate skin analysis, and the
automatic tests.

Built with [MediaPipe](https://developers.google.com/mediapipe),
[OpenCV](https://opencv.org) and [pygame](https://www.pygame.org).

## License

[MIT](LICENSE): free to use, change and share, as long as the copyright notice
stays. Copyright (c) 2026 Warda and Souljad.
