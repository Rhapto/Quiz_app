"""Loads study files from modules/<Subject>/<file>.  Each line: term - definition"""
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent / "modules"
SEPARATORS = (" - ", " – ", " — ", " -- ")


def natural_key(text):
    """Sort 'Lesson 2' before 'Lesson 10'."""
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", text)]


def pretty(name):
    """File name -> display name (drops the extension)."""
    return Path(name).stem.replace("_", " ")


def parse_line(line):
    """Return {'term', 'definition'} or None.

    Splits on ' - ' first so terms like 'Non-state actors - ...' keep their
    hyphen. Falls back to the first '-' (your original behavior).
    """
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    sep = next((s for s in SEPARATORS if s in line), "-")
    if sep not in line:
        return None
    term, definition = line.split(sep, 1)
    term, definition = term.strip(), definition.strip()
    if not term or not definition:
        return None
    return {"term": term, "definition": definition}


def load_cards(file_path):
    cards = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                card = parse_line(line)
                if card:
                    cards.append(card)
    except (OSError, UnicodeDecodeError):
        pass
    return cards


def get_definition_terms(base_path=BASE):
    """Returns {subject: {file_name: [card, ...]}} sorted naturally.
    Empty files/folders are skipped."""
    modules = {}
    if not base_path.is_dir():
        return modules
    for folder in sorted((p for p in base_path.iterdir() if p.is_dir()),
                         key=lambda p: natural_key(p.name)):
        files = {}
        for f in sorted((p for p in folder.iterdir()
                         if p.is_file() and not p.name.startswith(".")),
                        key=lambda p: natural_key(p.name)):
            cards = load_cards(f)
            if cards:
                files[f.name] = cards
        if files:
            modules[folder.name] = files
    return modules
