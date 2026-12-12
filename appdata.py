"""Where the app finds its bundled files and where it may write."""
import os
import sys

FROZEN = getattr(sys, "frozen", False)
# Bundled files: next to this file, or inside the installed app
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def resource_path(*parts):
    return os.path.join(BASE_DIR, *parts)


def user_data_dir():
    """Per-user writable folder (the install folder may be read-only)."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config")
    path = os.path.join(base, "KurrentReader")
    os.makedirs(path, exist_ok=True)
    return path
