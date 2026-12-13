# core/profiles.py — User profile management with local JSON storage

import os
import json
import time
from datetime import datetime
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from config import DATA_DIR


_RESERVED = {"con", "prn", "aux", "nul", "guest",
             *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def is_valid_name(name):
    """A profile name is also its file name, so keep it to safe characters."""
    if not isinstance(name, str):
        return False
    name = name.strip()
    if not (1 <= len(name) <= 30) or name.startswith('.'):
        return False
    if name.lower() in _RESERVED:
        return False
    return all(ch.isalnum() or ch in " -_.'" for ch in name)


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def list_profiles():
    """Return list of all profile names."""
    ensure_data_dir()
    profiles = []
    for f in os.listdir(DATA_DIR):
        if f.endswith('.json') and f != 'guest.json':
            name = f.replace('.json', '')
            profiles.append(name)
    return sorted(profiles)


def profile_exists(name):
    path = os.path.join(DATA_DIR, f"{name}.json")
    return os.path.exists(path)


def create_profile(name, age=None, gender=None, height_cm=None, weight_kg=None):
    """Create a new user profile and return it. Raises ValueError for an unsafe name."""
    if not is_valid_name(name):
        raise ValueError(f"Invalid profile name: {name!r}")
    name = name.strip()
    ensure_data_dir()
    profile = {
        "name": name,
        "created_at": datetime.now().isoformat(),
        "last_seen": datetime.now().isoformat(),
        "age": age,
        "gender": gender,
        "height_cm": height_cm,
        "weight_kg": weight_kg,
        "skin_sessions": [],      # list of skin analysis results
        "gym_sessions": [],       # list of gym/posture sessions
        "diet_plans": [],         # list of generated diet plans
        "stats": {
            "total_sessions": 0,
            "skin_scans": 0,
            "gym_sessions": 0,
            "diet_plans_generated": 0,
        }
    }
    save_profile(profile)
    return profile


def load_profile(name):
    """Load a profile by name. Returns None if not found."""
    path = os.path.join(DATA_DIR, f"{name}.json")
    if not os.path.exists(path):
        return None
    with open(path, 'r') as f:
        profile = json.load(f)
    # Update last seen
    profile['last_seen'] = datetime.now().isoformat()
    save_profile(profile)
    return profile


def save_profile(profile):
    """Save profile to disk."""
    ensure_data_dir()
    name = profile['name']
    path = os.path.join(DATA_DIR, f"{name}.json")
    with open(path, 'w') as f:
        json.dump(profile, f, indent=2)


def get_guest_profile():
    """Return a temporary guest profile (not saved to disk)."""
    return {
        "name": "Guest",
        "created_at": datetime.now().isoformat(),
        "last_seen": datetime.now().isoformat(),
        "age": None,
        "gender": None,
        "height_cm": None,
        "weight_kg": None,
        "skin_sessions": [],
        "gym_sessions": [],
        "diet_plans": [],
        "stats": {
            "total_sessions": 0,
            "skin_scans": 0,
            "gym_sessions": 0,
            "diet_plans_generated": 0,
        },
        "_is_guest": True
    }


def add_skin_session(profile, result: dict):
    """Append a skin analysis result to the profile."""
    result['timestamp'] = datetime.now().isoformat()
    profile['skin_sessions'].append(result)
    # Keep only last 50
    profile['skin_sessions'] = profile['skin_sessions'][-50:]
    profile['stats']['skin_scans'] += 1
    profile['stats']['total_sessions'] += 1
    if not profile.get('_is_guest'):
        save_profile(profile)


def add_gym_session(profile, result: dict):
    """Append a gym session result to the profile."""
    result['timestamp'] = datetime.now().isoformat()
    profile['gym_sessions'].append(result)
    profile['gym_sessions'] = profile['gym_sessions'][-50:]
    profile['stats']['gym_sessions'] += 1
    profile['stats']['total_sessions'] += 1
    if not profile.get('_is_guest'):
        save_profile(profile)


def add_diet_plan(profile, plan: dict):
    """Append a diet plan to the profile."""
    plan['timestamp'] = datetime.now().isoformat()
    profile['diet_plans'].append(plan)
    profile['diet_plans'] = profile['diet_plans'][-20:]
    profile['stats']['diet_plans_generated'] += 1
    if not profile.get('_is_guest'):
        save_profile(profile)


def update_body_stats(profile, age=None, gender=None, height_cm=None, weight_kg=None):
    """Update personal stats for the profile."""
    if age is not None:
        profile['age'] = age
    if gender is not None:
        profile['gender'] = gender
    if height_cm is not None:
        profile['height_cm'] = height_cm
    if weight_kg is not None:
        profile['weight_kg'] = weight_kg
    if not profile.get('_is_guest'):
        save_profile(profile)
