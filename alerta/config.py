"""Settings shared by the detector and the dashboard, saved to config.json (not committed)."""
import json
import os

from . import ROOT

PATH = os.path.join(ROOT, 'config.json')

DEFAULTS = {
    'mirror': True,                # show the camera like a mirror (selfie view)
    'night_mode': 'auto',          # off | auto | on  (feature 9)
    'volume': 0.5,                 # master alarm volume 0..1 (feature 1)
    'muted': False,
    'distraction_seconds': 2.0,    # no face for this long -> distraction alert (feature 6)
    'closed_threshold': 0.5,       # eye counts as closed when P(open) < this (feature 8 tunes it)
    'baseline_open': None,         # your normal P(open), measured by calibration
    'calib_seconds': 10.0,         # how long calibration watches your open eyes (3-20 s)
    'telegram_enabled': False,     # automatic emergency alerts by Telegram / email (feature 11)
    'telegram_bot_token': '',
    'telegram_chat_id': '',
    'email_address': '',           # Gmail account that sends the emergency email
    'email_app_password': '',      # its 16-character Google App Password (never your normal password)
    'email_to': '',                # recipients, comma separated
    'emergency_after': 2,          # critical alarms within 10 minutes before notifying
    'unresponsive_seconds': 10.0,  # eyes closed / no face this long -> immediate emergency alert
}


def load():
    cfg = dict(DEFAULTS)
    try:
        with open(PATH) as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return cfg


def save(cfg):
    with open(PATH, 'w') as f:
        json.dump(cfg, f, indent=2)
