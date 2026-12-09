"""Colors and fonts. Fonts are picked at start-up from the ones this computer has.

Two surfaces: the dark app background, and cream index cards that hold the text
of each question. Text on the background is light; text on a card is dark.
"""
import tkinter.font as tkfont

# Background and surfaces: soft charcoal, easy on the eyes at night
BG = "#1c1f26"
PAPER = BG              # kept so older code still works
SURFACE = "#262a33"     # raised panels
GRID_DOT = "#2a2f3a"

# Index cards: dark slate with muted ruled lines
CARD = "#262b36"
CARD_INK = "#d4d9e3"
CARD_MUTED = "#8a92a6"
CARD_HOVER = "#2f3543"
RULE_LINE = "#313747"
MARGIN = "#9c6670"

# Text on the background (light grey, not pure white)
INK = "#d9dee8"
INK_SOFT = "#8c94a8"
RULE = "#3a4150"        # borders and tracks

# Accents: muted amber, no neon
ACCENT = "#c9a46a"
ACCENT_HI = "#dcb985"
FOCUS = "#7d9fc4"
GHOST_HOVER = "#2d3340"
HOVER = ACCENT_HI

# Feedback
GOOD = "#7fc29b"
GOOD_SOFT = "#27382f"
BAD = "#d98b93"
BAD_SOFT = "#3b2a2e"
HINT = "#4d4628"

# One muted colour per study mode
MODE_COLORS = {
    "type": "#7aa7c7",    # blue
    "choice": "#9a8ac7",  # lavender
    "flash": "#c9a46a",   # amber
    "walk": "#7fb89c",    # sage
    "list": "#c98a92",    # dusty rose
}

# Repeating palette for banners and subject/module stripes
BAND = ["#c9a46a", "#7fb89c", "#7aa7c7", "#9a8ac7", "#c98a92"]

_SERIF_CHOICES = ["Iowan Old Style", "Palatino Linotype", "Palatino", "Book Antiqua",
                  "Georgia", "Times New Roman"]
_SANS_CHOICES = ["Avenir Next", "Segoe UI", "Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]

SERIF = "Times"
SANS = "Helvetica"


def init_fonts(root):
    global SERIF, SANS
    installed = set(tkfont.families(root))
    SERIF = next((f for f in _SERIF_CHOICES if f in installed), "Times")
    SANS = next((f for f in _SANS_CHOICES if f in installed), "Helvetica")


def serif(size, weight="normal"):
    return (SERIF, size, weight)


def sans(size, weight="normal"):
    return (SANS, size, weight)
