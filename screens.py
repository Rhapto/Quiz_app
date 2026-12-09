"""Screens that are not quiz rounds: home, browsing, setup, results, stats, and loading."""
import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import module
import scores
import theme
from logic import (ALL_MODULES, MODES, format_points, format_time, grade_message,
                   shuffled, QUESTION)
from widgets import (Bar, ColorDots, IndexCard, Ring, ScrollFrame, button, label,
                     row_button, striped)


class Page(tk.Frame):
    def __init__(self, app, **_):
        super().__init__(app, bg=theme.PAPER)
        self.app = app
        self.body = tk.Frame(self, bg=theme.PAPER)
        self.body.pack(fill="both", expand=True, padx=44, pady=30)

    def on_key(self, key):
        if key == "Escape":
            self.app.back()

    def heading(self, text, sub=""):
        label(self.body, text, theme.serif(28, "bold")).pack(anchor="w")
        if sub:
            label(self.body, sub, theme.sans(12), theme.INK_SOFT, wrap=680).pack(anchor="w", pady=(4, 0))
        tk.Frame(self.body, height=2, bg=theme.ACCENT).pack(fill="x", pady=(14, 22))

    def buttons(self, specs):
        row = tk.Frame(self.body, bg=theme.PAPER)
        row.pack(anchor="w", pady=(24, 0))
        for text, command, style in specs:
            button(row, text, command, style).pack(side="left", padx=(0, 12))
        return row


class HomePage(Page):
    def __init__(self, app, notice=""):
        super().__init__(app)
        top = tk.Frame(self.body, bg=theme.PAPER)
        top.pack(fill="x")

        left = tk.Frame(top, bg=theme.PAPER)
        left.pack(side="left", fill="both", expand=True, anchor="n")
        ColorDots(left, [theme.MODE_COLORS[k] for k in ("type", "choice", "flash", "walk", "list")]
                  ).pack(anchor="w", pady=(18, 0))
        label(left, "Quiz Master", theme.serif(46, "bold")).pack(anchor="w", pady=(10, 0))
        label(left, "Study the terms, then prove you know them.", theme.sans(15),
              theme.INK_SOFT, wrap=420).pack(anchor="w", pady=(10, 0))
        self.buttons([
            ("Start studying", lambda: app.show("subjects"), "primary"),
            ("Scores and stats", lambda: app.show("stats"), "ghost"),
            ("Load modules", lambda: app.show("load"), "ghost"),
        ])

        preview = IndexCard(top, width=290)
        preview.pack(side="right", anchor="n", padx=(24, 0))
        preview.show(QUESTION, app.sample_definition())

        label(self.body, app.summary(), theme.sans(12), theme.INK_SOFT, wrap=700).pack(
            anchor="w", pady=(40, 0))
        if notice:
            label(self.body, notice, theme.sans(13, "bold"), theme.GOOD, wrap=700).pack(
                anchor="w", pady=(10, 0))


class SubjectsPage(Page):
    def __init__(self, app):
        super().__init__(app)
        self.heading("Subjects", "Pick a subject to study.")
        if not app.data:
            label(self.body, "No modules found. Load a modules folder to begin.",
                  theme.sans(13), theme.INK_SOFT).pack(anchor="w")
        for i, name in enumerate(app.subjects()):
            count = len(app.modules_of(name))
            outer, inner = striped(self.body, theme.BAND[i % len(theme.BAND)])
            outer.pack(fill="x", pady=4)
            row_button(inner, f"{name}    {count} module{'s' if count != 1 else ''}",
                       lambda s=name: app.open_subject(s)).pack(fill="x")
        self.buttons([("Back", lambda: app.show("home"), "ghost")])


class ModulesPage(Page):
    def __init__(self, app):
        super().__init__(app)
        subject = app.subject
        self.heading(subject, "Pick a module, or study all of them together.")
        files = app.modules_of(subject)
        for i, file in enumerate(files):
            cards = app.cards_for(subject, file)
            best = self._best_for(subject, module.pretty(file))
            meta = f"    {len(cards)} terms" + (f"    best {best:.0f}%" if best is not None else "")
            outer, inner = striped(self.body, theme.BAND[i % len(theme.BAND)])
            outer.pack(fill="x", pady=4)
            row_button(inner, module.pretty(file) + meta,
                       lambda f=file: app.open_module(f)).pack(fill="x")
        if len(files) > 1:
            total = len(app.cards_for(subject, ALL_MODULES))
            outer, inner = striped(self.body, theme.ACCENT)
            outer.pack(fill="x", pady=(14, 4))
            row_button(inner, f"All modules combined    {total} terms",
                       lambda: app.open_module(ALL_MODULES)).pack(fill="x")
        self.buttons([("Back", lambda: app.show("subjects"), "ghost")])

    @staticmethod
    def _best_for(subject, module_label):
        key = f"{subject} / {module_label}"
        results = [scores.best_percent(key, m["name"]) for m in MODES if m["scored"]]
        results = [r for r in results if r is not None]
        return max(results) if results else None


class ModesPage(Page):
    def __init__(self, app):
        super().__init__(app)
        key = app.current_key()
        self.heading(key, f"{len(app.current_cards())} terms loaded.")
        for mode in MODES:
            if mode["scored"]:
                best = scores.best_percent(key, mode["name"])
                meta = f"best {best:.0f}%" if best is not None else "not played yet"
            else:
                meta = "practice, not scored"
            outer, inner = striped(self.body, theme.MODE_COLORS[mode["kind"]])
            outer.pack(fill="x", pady=(4, 10))
            row_button(inner, f"{mode['name']}    {meta}",
                       lambda m=mode: app.choose_mode(m)).pack(fill="x")
            label(inner, mode["desc"], theme.sans(12), theme.INK_SOFT, wrap=680).pack(
                anchor="w", padx=4, pady=(4, 0))
        self.buttons([("Back", lambda: app.show("modules"), "ghost")])


class SetupPage(Page):
    def __init__(self, app, mode):
        super().__init__(app)
        self.mode = mode
        self.cards = app.current_cards()
        total = len(self.cards)
        self.heading(mode["name"], f"How many terms? Enter fewer to practice a smaller set. "
                                   f"Up to {total}.")
        row = tk.Frame(self.body, bg=theme.PAPER)
        row.pack(anchor="w")
        label(row, "Number of terms", theme.sans(13)).pack(side="left", padx=(0, 16))
        self.count = tk.Spinbox(row, from_=1, to=total, width=6, font=theme.serif(20),
                                justify="center", bg=theme.CARD, fg=theme.CARD_INK, relief="flat",
                                highlightthickness=2, highlightbackground=theme.RULE,
                                highlightcolor=theme.FOCUS)
        self.count.delete(0, "end")
        self.count.insert(0, str(total))
        self.count.pack(side="left")
        self.error = label(self.body, "", theme.sans(12, "bold"), theme.BAD)
        self.error.pack(anchor="w", pady=(12, 0))
        self.buttons([
            ("Start", self.start, "primary"),
            ("Back", lambda: app.show("modes"), "ghost"),
        ])

    def start(self):
        total = len(self.cards)
        try:
            count = int(self.count.get())
        except ValueError:
            count = 0
        if not 1 <= count <= total:
            self.error.config(text=f"Enter a number from 1 to {total}.")
            return
        self.app.start_quiz(self.mode, shuffled(self.cards)[:count], save=True)


class ResultsPage(Page):
    def __init__(self, app, session, key, mode, prev, saved, seconds):
        super().__init__(app)
        self.heading("Session complete", f"{key}  —  {mode['name']}")
        percent = session.percent

        top = tk.Frame(self.body, bg=theme.PAPER)
        top.pack(fill="x")
        ring = Ring(top, size=170)
        ring.pack(side="left", padx=(0, 36))
        ring.show(percent, theme.GOOD if percent >= 75 else theme.ACCENT)

        facts = tk.Frame(top, bg=theme.PAPER)
        facts.pack(side="left", fill="x", expand=True, anchor="n")
        label(facts, grade_message(percent), theme.serif(22, "bold")).pack(anchor="w")
        rows = [
            ("Score", f"{format_points(session.points)} of {session.denominator}"),
            ("Best streak", str(session.best_streak)),
            ("Time", format_time(seconds)),
            ("Average per question", f"{seconds / max(session.answered, 1):.0f} s"),
        ]
        for name, value in rows:
            line = tk.Frame(facts, bg=theme.PAPER)
            line.pack(fill="x", pady=2)
            label(line, name, theme.sans(12), theme.INK_SOFT).pack(side="left")
            label(line, value, theme.sans(12, "bold")).pack(side="right")

        note = ""
        if saved and (prev is None or percent > prev) and session.total >= 3:
            note = "New personal best for this module and mode."
        elif prev is not None:
            note = f"Your best here: {prev:.0f}%"
        if note:
            label(facts, note, theme.sans(12, "bold")).pack(anchor="w", pady=(14, 0))
        if session.quit_early:
            label(facts, "You ended early, so the score counts only the questions you answered.",
                  theme.sans(12), theme.INK_SOFT, wrap=420).pack(anchor="w", pady=(6, 0))

        if session.missed:
            label(self.body, f"Review these ({len(session.missed)})",
                  theme.serif(18, "bold")).pack(anchor="w", pady=(26, 0))
            review = ScrollFrame(self.body, height=190)
            review.pack(fill="x", pady=(6, 0))
            for card in session.missed:
                label(review.inner, card["term"], theme.serif(15, "bold")).pack(anchor="w", pady=(8, 0))
                label(review.inner, card["definition"], theme.sans(12), theme.INK_SOFT,
                      wrap=680).pack(anchor="w")

        actions = []
        if session.missed and not session.quit_early:
            missed = list(session.missed)
            actions.append((f"Retry {len(missed)} missed",
                            lambda: app.start_quiz(mode, missed, save=False), "primary"))
        actions.append(("Back to modes", lambda: app.show("modes"), "ghost"))
        actions.append(("Home", lambda: app.show("home"), "ghost"))
        self.buttons(actions)


class StatsPage(Page):
    def __init__(self, app, notice=""):
        super().__init__(app)
        self.heading("Scores and stats",
                     "Saved on this computer. Export a copy to keep it, or import one.")
        self.buttons([
            ("Export scores", self.export, "ghost"),
            ("Import scores", self.import_scores, "ghost"),
            ("Reset scores", self.reset, "ghost"),
        ])
        if notice:
            label(self.body, notice, theme.sans(12, "bold"), theme.GOOD, wrap=700).pack(
                anchor="w", pady=(14, 0))

        frame = ScrollFrame(self.body)
        frame.pack(fill="both", expand=True, pady=(14, 0))
        inner = frame.inner
        history = scores.history()
        if not history:
            label(inner, "No scores yet. Finish a quiz and it will show up here.",
                  theme.sans(13), theme.INK_SOFT).pack(anchor="w")
            return
        self._overview(inner, history)
        self._bests(inner)
        self._recent(inner, history)

    def _overview(self, parent, history):
        questions = sum(h["total"] for h in history)
        average = sum(h["percent"] for h in history) / len(history)
        best = max(h["percent"] for h in history)
        facts = tk.Frame(parent, bg=theme.PAPER)
        facts.pack(fill="x", pady=(0, 18))
        for value, name in [(str(len(history)), "Sessions"), (str(questions), "Questions"),
                            (f"{average:.0f}%", "Average"), (f"{best:.0f}%", "Best session")]:
            cell = tk.Frame(facts, bg=theme.PAPER)
            cell.pack(side="left", fill="x", expand=True, anchor="n")
            label(cell, value, theme.serif(26, "bold")).pack(anchor="w")
            label(cell, name, theme.sans(11), theme.INK_SOFT).pack(anchor="w")

    def _bests(self, parent):
        label(parent, "Best per module and mode", theme.sans(13, "bold")).pack(anchor="w")
        for (key, mode), pct in sorted(scores.bests().items()):
            row = tk.Frame(parent, bg=theme.PAPER)
            row.pack(fill="x", pady=(8, 0))
            label(row, f"{key}  —  {mode}", theme.sans(12)).pack(anchor="w")
            line = tk.Frame(row, bg=theme.PAPER)
            line.pack(fill="x")
            bar = Bar(line, height=8, width=10)
            bar.pack(side="left", fill="x", expand=True)
            bar.set(pct / 100)
            label(line, f"{pct:.0f}%", theme.sans(12, "bold")).pack(side="right", padx=(12, 0))

    def _recent(self, parent, history):
        label(parent, "Last 8 sessions", theme.sans(13, "bold")).pack(anchor="w", pady=(22, 0))
        for h in history[-8:][::-1]:
            text = (f"{h['date']}    {h['percent']:.0f}%    {format_points(h['points'])}/"
                    f"{h['total']}    {h['key']}  —  {h['mode']}")
            label(parent, text, theme.sans(12), theme.INK_SOFT, wrap=700).pack(anchor="w", pady=2)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self, title="Export scores",
                                            defaultextension=".json", initialfile="scores.json",
                                            filetypes=[("JSON files", "*.json")])
        if not path:
            return
        try:
            Path(path).write_text(json.dumps({"history": scores.history()}, indent=2),
                                  encoding="utf-8")
        except OSError as err:
            return self.app.show("stats", notice=f"Could not save that file: {err}")
        self.app.show("stats", notice=f"Saved a copy to {path}")

    def import_scores(self):
        path = filedialog.askopenfilename(parent=self, title="Import scores",
                                          filetypes=[("JSON files", "*.json")])
        if not path:
            return
        try:
            entries = json.loads(Path(path).read_text(encoding="utf-8"))["history"]
            if not isinstance(entries, list):
                raise ValueError("history is not a list")
        except (OSError, ValueError, KeyError, TypeError):
            return self.app.show("stats", notice="That file is not a valid scores.json.")
        added = scores.merge_history(entries)
        self.app.show("stats", notice=f"Added {added} new sessions.")

    def reset(self):
        if messagebox.askyesno("Delete all scores",
                               "This removes every saved session. Continue?", parent=self):
            scores.reset()
            self.app.show("stats", notice="All scores deleted.")


class LoadPage(Page):
    def __init__(self, app, notice=""):
        super().__init__(app)
        self.heading("Load modules",
                     "Pick a folder with one subfolder per subject. Each .txt file inside a "
                     "subject folder is one module. Each line is: term - definition. "
                     "Lines that start with # are ignored.")
        label(self.body, f"Currently using: {app.modules_dir}", theme.sans(12), theme.INK_SOFT,
              wrap=700).pack(anchor="w")
        self.buttons([
            ("Choose modules folder", self.choose, "primary"),
            ("Use bundled modules", self.use_bundled, "ghost"),
            ("Back", lambda: app.show("home"), "ghost"),
        ])
        self.status = label(self.body, notice, theme.sans(12, "bold"), theme.BAD, wrap=700)
        self.status.pack(anchor="w", pady=(16, 0))

    def choose(self):
        folder = filedialog.askdirectory(parent=self, title="Choose your modules folder")
        if not folder:
            return
        if not module.get_definition_terms(Path(folder)):
            self.status.config(text="No terms found there. Choose the folder that contains "
                                    "your subject folders.")
            return
        self.app.set_modules_dir(folder)
        self.app.show("home", notice=f"Loaded modules from {folder}.")

    def use_bundled(self):
        self.app.set_modules_dir(module.BASE)
        self.app.show("home", notice="Using the bundled modules.")
