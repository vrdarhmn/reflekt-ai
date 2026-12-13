# Smart Mirror — Setup Guide (Raspberry Pi 5, Python 3.11)

## The Python Version Problem & Fix

Python 3.13 does not have MediaPipe wheels yet. We use `pyenv` to install
Python 3.11 side-by-side, then run the whole project in a virtual env on 3.11.

---

## Step 1 — Install pyenv

```bash
curl https://pyenv.run | bash
```

Add to your ~/.bashrc:
```bash
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
```

Reload shell:
```bash
source ~/.bashrc
```

---

## Step 2 — Install Python 3.11

```bash
sudo apt-get update
sudo apt-get install -y build-essential libssl-dev zlib1g-dev \
  libbz2-dev libreadline-dev libsqlite3-dev curl \
  libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev \
  libffi-dev liblzma-dev

pyenv install 3.11.9
```

---

## Step 3 — Set up virtual environment

```bash
cd ~/smart_mirror
pyenv local 3.11.9
python -m venv venv
source venv/bin/activate
```

---

## Step 4 — Install dependencies

```bash
pip install --upgrade pip
pip install opencv-python==4.8.1.78
pip install mediapipe==0.10.9
pip install pygame==2.5.2
pip install numpy==1.26.4
pip install Pillow==10.2.0
pip install scikit-learn==1.3.2
pip install scipy==1.11.4
```

Pi Camera (v2 or v3) extra step:
```bash
pip install picamera2
sudo apt-get install -y python3-libcamera python3-kms++
```

---

## Step 5 — Run

```bash
source venv/bin/activate
python main.py
```

If running over SSH:
```bash
export DISPLAY=:0
python main.py
```

---

## Hand Gesture Controls

| Gesture | Action |
|---|---|
| Index finger up | Move cursor |
| Index + Middle fingers up | CLICK / Select |
| Fist (all fingers curled) | Go Back |
| Open palm (all 5 fingers) | Home screen |

---

## Troubleshooting

Camera index: try 0 or 1 in config.py if camera doesn't open.
MediaPipe check: `python -c "import mediapipe; print(mediapipe.__version__)"`
Display from SSH: `export DISPLAY=:0`

---

## Running on a laptop (Windows) — no Pi needed

```powershell
py -3.12 -m venv venv
venv\Scripts\python -m pip install -r requirements-laptop.txt
venv\Scripts\python -m pip install --no-deps -r requirements-laptop-nodeps.txt
venv\Scripts\python main.py
```

- It opens in a window scaled to your screen (F11 = fullscreen, Esc = quit).
- Camera: the laptop webcam is used automatically. To use a photo or video
  instead of a camera (for demos or testing):
  `$env:REFLEKT_CAMERA="C:\path\to\video.mp4"; venv\Scripts\python main.py`
- Mouse backup: move the mouse to steer, left click = click, right click = back.
- Keyboard: H = home, Backspace = back (inside a module), Esc = quit.

## Automatic tests

```powershell
venv\Scripts\python tests\run_tests.py
```

Tests profiles, diet maths, rep counting, every hand gesture, the real AI on
sample photos, and clicks through every screen of the real app. Screenshots go
to `tests\screenshots\`. Your real profiles are never touched.
