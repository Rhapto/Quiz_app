"""Quiz rules with no interface code: answer checking, hints, scoring, and modes."""
import difflib
import random
import re
import time

ALL_MODULES = "__all__"
QUESTION = "What term does this describe?"
CHOICE_QUESTION = "Which term matches this definition?"
FUZZY_THRESHOLD = 0.85
FUZZY_MIN_LENGTH = 5

MODES = [
    {"kind": "type", "name": "Type the answer", "scored": True, "count": True,
     "desc": "Read the definition and type the term. A hint costs half a point."},
    {"kind": "choice", "name": "Multiple choice", "scored": True, "count": True,
     "desc": "Pick the matching term from four options. Keys 1 to 4 also work."},
    {"kind": "flash", "name": "Flashcards", "scored": True, "count": True,
     "desc": "Flip each card. Cards you miss come back until you know them."},
    {"kind": "walk", "name": "Guided walkthrough", "scored": False, "count": False,
     "desc": "See the term first, then its meaning. Practice only, not scored."},
    {"kind": "list", "name": "Show all terms", "scored": False, "count": False,
     "desc": "Read every term and definition, six at a time."},
]


def normalize(text):
    text = re.sub(r"[^\w\s]", " ", text.lower())
    words = text.split()
    if words and words[0] in ("the", "a", "an"):
        words = words[1:]
    return " ".join(words)


def accepted_answers(term):
    """'World Bank (WB)' accepts 'World Bank', 'WB' and the full text."""
    variants = {term, re.sub(r"\(.*?\)", "", term)}
    variants.update(re.findall(r"\((.*?)\)", term))
    return {normalize(v) for v in variants if normalize(v)}


def grade_answer(given, term):
    """Returns 'blank', 'correct', 'close' (small typo) or 'wrong'."""
    g = normalize(given)
    if not g:
        return "blank"
    options = accepted_answers(term)
    if g in options:
        return "correct"
    for option in options:
        if (len(option) >= FUZZY_MIN_LENGTH
                and difflib.SequenceMatcher(None, g, option).ratio() >= FUZZY_THRESHOLD):
            return "close"
    return "wrong"


def letter_count(term):
    return len(re.sub(r"\W", "", term))


def make_hint(term, level):
    """Reveal `level` letters; everything else becomes underscores."""
    shown, out = 0, []
    for ch in term:
        if not ch.isalnum():
            out.append(ch)
        elif shown < level:
            out.append(ch)
            shown += 1
        else:
            out.append("_")
    return "".join(out)


def build_options(card, cards):
    """The right card plus up to three other terms from the same set, shuffled."""
    others = [c for c in cards if c["term"] != card["term"]]
    options = random.sample(others, min(3, len(others))) + [card]
    random.shuffle(options)
    return options


def shuffled(cards):
    return random.sample(cards, len(cards))


def grade_message(percent):
    if percent >= 90:
        return "Outstanding."
    if percent >= 75:
        return "Great job."
    if percent >= 60:
        return "Good effort. Keep going."
    return "Keep practicing. You'll get there."


def format_points(value):
    return f"{value:g}"


def format_time(seconds):
    return f"{int(seconds // 60)}m {int(seconds % 60)}s"


class Session:
    def __init__(self, total):
        self.total = total
        self.points = 0.0
        self.answered = 0
        self.streak = 0
        self.best_streak = 0
        self.missed = []
        self.quit_early = False
        self.start = time.time()

    def right(self, points=1.0):
        self.points += points
        self.answered += 1
        self.streak += 1
        self.best_streak = max(self.best_streak, self.streak)

    def wrong(self, card):
        self.answered += 1
        self.streak = 0
        self.missed.append(card)

    def seen(self):
        """A card answered correctly on a repeat: counted, but no points."""
        self.answered += 1

    @property
    def denominator(self):
        if self.quit_early:
            return max(self.answered, 1)
        return max(self.total, 1)

    @property
    def percent(self):
        return self.points / self.denominator * 100

    def elapsed(self):
        return time.time() - self.start
