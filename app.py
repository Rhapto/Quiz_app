"""The main window. It owns the loaded modules and swaps one screen for the next."""
import json
import tkinter as tk
from pathlib import Path

import module
import theme
from logic import ALL_MODULES
from quiz import ChoicePage, FlashPage, ListPage, TypedPage, WalkPage
from widgets import Banner
from screens import (HomePage, LoadPage, ModesPage, ModulesPage, ResultsPage,
                     SetupPage, StatsPage, SubjectsPage)

SETTINGS_FILE = Path(__file__).resolve().parent / "settings.json"
BACK_TO = {"subjects": "home", "modules": "subjects", "modes": "modules",
           "setup": "modes", "stats": "home", "load": "home", "results": "modes"}
PAGES = {"home": HomePage, "subjects": SubjectsPage, "modules": ModulesPage,
         "modes": ModesPage, "setup": SetupPage, "stats": StatsPage,
         "load": LoadPage, "results": ResultsPage}
QUIZ_PAGES = {"type": TypedPage, "choice": ChoicePage, "flash": FlashPage,
              "walk": WalkPage, "list": ListPage}


class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Quiz Master")
        self.geometry("900x700")
        self.minsize(680, 540)
        self.configure(bg=theme.PAPER)
        theme.init_fonts(self)
        self.banner = Banner(self)
        self.banner.pack(fill="x", side="top")

        self.modules_dir = self._read_settings()
        self.data = {}
        self.subject = None
        self.file = None
        self.screen = None
        self.screen_name = None
        self.reload_modules()

        self.bind_all("<Key>", self._on_key)
        self.show("home")

    # Settings and modules
    def _read_settings(self):
        try:
            saved = Path(json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))["modules_dir"])
            if saved.is_dir():
                return saved
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return module.BASE

    def _save_settings(self):
        try:
            SETTINGS_FILE.write_text(json.dumps({"modules_dir": str(self.modules_dir)}),
                                     encoding="utf-8")
        except OSError:
            pass

    def reload_modules(self):
        self.data = module.get_definition_terms(self.modules_dir)
        if self.subject not in self.data:
            self.subject = None

    def set_modules_dir(self, path):
        self.modules_dir = Path(path)
        self._save_settings()
        self.reload_modules()

    def subjects(self):
        return list(self.data)

    def modules_of(self, subject):
        return list(self.data[subject])

    def cards_for(self, subject, file):
        if file == ALL_MODULES:
            return [card for cards in self.data[subject].values() for card in cards]
        return self.data[subject][file]

    def current_cards(self):
        return self.cards_for(self.subject, self.file)

    def current_key(self):
        label = "All modules" if self.file == ALL_MODULES else module.pretty(self.file)
        return f"{self.subject} / {label}"

    def summary(self):
        if not self.data:
            return "No modules found yet. Load a modules folder to begin."
        modules = sum(len(files) for files in self.data.values())
        terms = sum(len(cards) for files in self.data.values() for cards in files.values())
        subjects = "subject" if len(self.data) == 1 else "subjects"
        mods = "module" if modules == 1 else "modules"
        return f"{len(self.data)} {subjects}, {modules} {mods}, {terms} terms."

    def sample_definition(self):
        for files in self.data.values():
            for cards in files.values():
                return cards[0]["definition"]
        return "Load a modules folder to see your own terms here."

    # Navigation
    def show(self, name, **kwargs):
        if self.screen is not None:
            self.screen.destroy()
        if name == "quiz":
            page = QUIZ_PAGES[kwargs["mode"]["kind"]](self, **kwargs)
        else:
            page = PAGES[name](self, **kwargs)
        page.pack(fill="both", expand=True)
        self.screen = page
        self.screen_name = name

    def open_subject(self, subject):
        self.subject = subject
        self.file = None
        self.show("modules")

    def open_module(self, file):
        self.file = file
        self.show("modes")

    def choose_mode(self, mode):
        if mode["count"]:
            self.show("setup", mode=mode)
        else:
            self.start_quiz(mode, self.current_cards(), save=False)

    def start_quiz(self, mode, pool, save):
        self.show("quiz", mode=mode, pool=pool, save=save)

    def back(self):
        if self.screen_name == "quiz":
            self.screen.end()
        elif self.screen_name in BACK_TO:
            self.show(BACK_TO[self.screen_name])

    def _on_key(self, event):
        widget = event.widget
        if isinstance(widget, (tk.Entry, tk.Spinbox)) and event.keysym != "Escape":
            return
        if event.keysym == "space" and isinstance(widget, tk.Button):
            return
        handler = getattr(self.screen, "on_key", None)
        if handler is not None:
            handler(event.keysym)
