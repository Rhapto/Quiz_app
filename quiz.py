"""Quiz screens. Each study mode is one page class that draws its own questions."""
import math
import tkinter as tk

import scores
import theme
from logic import (CHOICE_QUESTION, QUESTION, Session, build_options, format_points,
                   grade_answer, letter_count, make_hint)
from widgets import Bar, IndexCard, button, label, row_button


class QuizPage(tk.Frame):
    def __init__(self, app, mode, pool, save):
        super().__init__(app, bg=theme.PAPER)
        self.app = app
        self.mode = mode
        self.pool = pool
        self.save = save and mode["scored"]
        self.key_name = app.current_key()
        self.all_cards = app.current_cards()
        self.index = 0
        self.sess = Session(len(pool)) if mode["scored"] else None
        self._build_header()
        self.body = tk.Frame(self, bg=theme.PAPER)
        self.body.pack(fill="both", expand=True, padx=44, pady=(18, 30))
        self.setup()
        self.render()

    def _build_header(self):
        tk.Frame(self, height=6, bg=theme.MODE_COLORS[self.mode["kind"]]).pack(fill="x")
        head = tk.Frame(self, bg=theme.PAPER)
        head.pack(fill="x", padx=44, pady=(26, 0))
        top = tk.Frame(head, bg=theme.PAPER)
        top.pack(fill="x")
        label(top, f"{self.key_name}  —  {self.mode['name']}",
              theme.sans(12, "bold"), theme.INK_SOFT).pack(side="left")
        button(top, "End session", self.end, "ghost").pack(side="right")

        row = tk.Frame(head, bg=theme.PAPER)
        row.pack(fill="x", pady=(12, 0))
        self.count = label(row, "", theme.sans(12), theme.INK_SOFT)
        self.count.pack(side="right")
        self.score = label(row, "", theme.sans(12, "bold"))
        self.score.pack(side="right", padx=(0, 18))
        self.bar = Bar(row, height=6, width=10)
        self.bar.pack(side="left", fill="x", expand=True)
        tk.Frame(self, height=2, bg=theme.RULE).pack(fill="x", padx=44, pady=(14, 0))

    def render(self):
        for child in self.body.winfo_children():
            child.destroy()
        fraction, text = self.progress()
        self.bar.set(fraction)
        self.count.config(text=text)
        self.score.config(text=self._score_text())
        self.build_body(self.body)

    def _score_text(self):
        if self.sess is None:
            return ""
        text = f"Score {format_points(self.sess.points)}"
        if self.sess.streak >= 2:
            text += f"    {self.sess.streak} in a row"
        return text

    # Hooks for the study modes
    def setup(self):
        pass

    def progress(self):
        return 0.0, ""

    def build_body(self, parent):
        pass

    def on_key(self, key):
        if key == "Escape":
            self.end()

    # Shared behaviour
    def question_card(self, parent, question, text, term_style=False):
        card = IndexCard(parent, width=760)
        card.pack(fill="x")
        card.show(question, text, term_style)
        return card

    def feedback_block(self, parent, kind, text, last):
        color = theme.GOOD if kind == "good" else theme.BAD
        label(parent, text, theme.sans(14, "bold"), color, wrap=680).pack(anchor="w", pady=(22, 0))
        continue_button = button(parent, "See results" if last else "Continue", self.advance)
        continue_button.pack(anchor="w", pady=(20, 0))
        continue_button.focus_set()

    def advance(self):
        pass

    def end(self):
        if self.mode["scored"]:
            self.sess.quit_early = True
            self.finish()
        else:
            self.app.show("modes")

    def finish(self):
        if not self.mode["scored"] or self.sess.answered == 0:
            self.app.show("modes")
            return
        previous = scores.best_percent(self.key_name, self.mode["name"])
        seconds = self.sess.elapsed()
        if self.save:
            scores.record(self.key_name, self.mode["name"], self.sess.points,
                          self.sess.denominator, self.sess.best_streak, seconds)
        self.app.show("results", session=self.sess, key=self.key_name, mode=self.mode,
                      prev=previous, saved=self.save, seconds=seconds)


class TypedPage(QuizPage):
    def setup(self):
        self.phase = "ask"
        self.hints = 0
        self.typed = ""
        self.feedback = None

    def progress(self):
        total = len(self.pool)
        return self.index / total, f"Question {self.index + 1} of {total}"

    def build_body(self, parent):
        card = self.pool[self.index]
        self.question_card(parent, QUESTION, card["definition"])
        if self.phase == "feedback":
            kind, text = self.feedback
            self.feedback_block(parent, kind, text, last=self.index == len(self.pool) - 1)
            return

        self.entry = tk.Entry(parent, font=theme.serif(20), bg=theme.CARD, fg=theme.CARD_INK,
                              insertbackground=theme.CARD_INK, relief="flat", highlightthickness=2,
                              highlightbackground=theme.RULE, highlightcolor=theme.FOCUS)
        self.entry.pack(fill="x", pady=(26, 0), ipady=8)
        self.entry.insert(0, self.typed)
        self.entry.bind("<Return>", lambda e: self.check())
        self.entry.focus_set()

        if self.hints:
            tk.Label(parent, text=make_hint(card["term"], self.hints), font=theme.serif(18),
                     bg=theme.HINT, fg=theme.CARD_INK, padx=10, pady=4).pack(anchor="w", pady=(16, 0))

        row = tk.Frame(parent, bg=theme.PAPER)
        row.pack(anchor="w", pady=(22, 0))
        button(row, "Check answer", self.check).pack(side="left", padx=(0, 12))
        hint_button = button(row, "Show hint", self.hint, "ghost")
        hint_button.pack(side="left", padx=(0, 12))
        if self.hints >= letter_count(card["term"]):
            hint_button.config(state="disabled")
        button(row, "Skip", self.skip, "ghost").pack(side="left")

    def check(self):
        if self.phase != "ask":
            return
        raw = self.entry.get()
        if not raw.strip():
            return
        card = self.pool[self.index]
        result = grade_answer(raw, card["term"])
        if result in ("correct", "close"):
            points = 0.5 if self.hints else 1.0
            self.sess.right(points)
            opening = "Correct." if result == "correct" else f"Close enough. Spelling: {card['term']}."
            gained = "+0.5 with a hint." if self.hints else "+1 point."
            self.feedback = ("good", f"{opening} {gained}")
        else:
            self.sess.wrong(card)
            self.feedback = ("bad", f"Not quite. The answer is {card['term']}.")
        self.phase = "feedback"
        self.render()

    def hint(self):
        self.typed = self.entry.get()
        self.hints = min(self.hints + 1, letter_count(self.pool[self.index]["term"]))
        self.render()

    def skip(self):
        card = self.pool[self.index]
        self.sess.wrong(card)
        self.feedback = ("bad", f"Skipped. The answer is {card['term']}.")
        self.phase = "feedback"
        self.render()

    def advance(self):
        if self.phase != "feedback":
            return
        self.index += 1
        self.phase = "ask"
        self.hints = 0
        self.typed = ""
        self.feedback = None
        if self.index >= len(self.pool):
            self.finish()
        else:
            self.render()

    def on_key(self, key):
        if key == "Escape":
            self.end()
        elif key == "Return" and self.phase == "feedback":
            self.advance()


class ChoicePage(QuizPage):
    def setup(self):
        self._prepare()

    def _prepare(self):
        self.options = build_options(self.pool[self.index], self.all_cards)
        self.phase = "ask"
        self.choice = None
        self.feedback = None

    def progress(self):
        total = len(self.pool)
        return self.index / total, f"Question {self.index + 1} of {total}"

    def build_body(self, parent):
        card = self.pool[self.index]
        self.question_card(parent, CHOICE_QUESTION, card["definition"])
        options_frame = tk.Frame(parent, bg=theme.PAPER)
        options_frame.pack(fill="x", pady=(24, 0))
        answered = self.phase == "feedback"
        for i, option in enumerate(self.options):
            background = theme.CARD
            if answered:
                if option is card:
                    background = theme.GOOD_SOFT
                elif i == self.choice:
                    background = theme.BAD_SOFT
            choice_button = row_button(options_frame, f"{i + 1}    {option['term']}",
                                       lambda i=i: self.choose(i))
            choice_button.config(bg=background, activebackground=background)
            if answered:
                choice_button.config(state="disabled")
            choice_button.pack(fill="x", pady=4)
        if answered:
            kind, text = self.feedback
            self.feedback_block(parent, kind, text, last=self.index == len(self.pool) - 1)

    def choose(self, i):
        if self.phase != "ask":
            return
        card = self.pool[self.index]
        self.choice = i
        if self.options[i] is card:
            self.sess.right()
            self.feedback = ("good", "Correct. +1 point.")
        else:
            self.sess.wrong(card)
            self.feedback = ("bad", f"Not quite. The answer is {card['term']}.")
        self.phase = "feedback"
        self.render()

    def advance(self):
        if self.phase != "feedback":
            return
        self.index += 1
        if self.index >= len(self.pool):
            self.finish()
        else:
            self._prepare()
            self.render()

    def on_key(self, key):
        if key == "Escape":
            self.end()
        elif key == "Return" and self.phase == "feedback":
            self.advance()
        elif key.isdigit() and self.phase == "ask":
            number = int(key)
            if 1 <= number <= len(self.options):
                self.choose(number - 1)


class FlashPage(QuizPage):
    def setup(self):
        self.queue = list(self.pool)
        self.current = None
        self.flipped = False
        self.busy = False
        self.missed_ids = set()
        self._next_card()

    def _next_card(self):
        self.current = self.queue.pop(0) if self.queue else None
        self.flipped = False

    def progress(self):
        total = self.sess.total
        left = len(self.queue) + (1 if self.current else 0)
        done = total - left
        return done / total, f"Card {min(done + 1, total)} of {total}"

    def build_body(self, parent):
        card = self.current
        self.card_view = IndexCard(parent, width=760)
        self.card_view.pack(fill="x")
        if self.flipped:
            self.card_view.show("Term", card["term"], term_style=True)
        else:
            self.card_view.show(QUESTION, card["definition"])

        row = tk.Frame(parent, bg=theme.PAPER)
        row.pack(anchor="w", pady=(24, 0))
        if self.flipped:
            button(row, "I knew it", lambda: self.answer(True)).pack(side="left", padx=(0, 12))
            button(row, "Not yet", lambda: self.answer(False), "ghost").pack(side="left")
        else:
            button(row, "Flip card", self.flip).pack(side="left")

    def flip(self):
        if self.flipped or self.busy or self.current is None:
            return
        self.busy = True
        steps = [i / 6 for i in range(5, -1, -1)] + [i / 6 for i in range(1, 7)]
        self._animate(steps, 0)

    def _animate(self, steps, k):
        try:
            if k == 6:
                self.flipped = True
                self.card_view.show("Term", self.current["term"], term_style=True)
            if k >= len(steps):
                self.busy = False
                self.render()
                return
            if not self.card_view.set_scale(steps[k]):
                return
            self.after(16, lambda: self._animate(steps, k + 1))
        except tk.TclError:
            return

    def answer(self, known):
        card = self.current
        if known:
            if id(card) in self.missed_ids:
                self.sess.seen()
            else:
                self.sess.right()
        else:
            if id(card) not in self.missed_ids:
                self.missed_ids.add(id(card))
                self.sess.wrong(card)
            self.queue.insert(min(3, len(self.queue)), card)
        self._next_card()
        if self.current is None:
            self.finish()
        else:
            self.render()

    def on_key(self, key):
        if key == "Escape":
            self.end()
        elif key in ("space", "Return") and not self.flipped:
            self.flip()
        elif self.flipped and key == "1":
            self.answer(True)
        elif self.flipped and key == "2":
            self.answer(False)


class WalkPage(QuizPage):
    def setup(self):
        self.step = 0
        self.done = False

    def progress(self):
        total = len(self.pool)
        if self.done:
            return 1.0, f"{total} of {total}"
        shown = self.step // 2
        return shown / total, f"Card {shown + 1} of {total}"

    def build_body(self, parent):
        if self.done:
            label(parent, "You went through every card.", theme.serif(24, "bold")).pack(
                anchor="w", pady=(30, 0))
            button(parent, "Back to modes", lambda: self.app.show("modes")).pack(
                anchor="w", pady=(20, 0))
            return
        i, revealed = divmod(self.step, 2)
        card = self.pool[i]
        self.question_card(parent, "Term", card["term"], term_style=True)
        if revealed:
            self.question_card(parent, "Meaning", card["definition"])

        row = tk.Frame(parent, bg=theme.PAPER)
        row.pack(anchor="w", pady=(24, 0))
        previous = button(row, "Previous", self.go_prev, "ghost")
        previous.pack(side="left", padx=(0, 12))
        if self.step == 0:
            previous.config(state="disabled")
        if not revealed:
            next_text = "Reveal meaning"
        elif i == len(self.pool) - 1:
            next_text = "Finish"
        else:
            next_text = "Next card"
        button(row, next_text, self.go_next).pack(side="left")

    def go_next(self):
        if self.done:
            return
        self.step += 1
        if self.step >= 2 * len(self.pool):
            self.done = True
        self.render()

    def go_prev(self):
        if self.done:
            self.done = False
            self.step = 2 * len(self.pool) - 1
        elif self.step > 0:
            self.step -= 1
        self.render()

    def on_key(self, key):
        if key == "Escape":
            self.end()
        elif key in ("Right", "Return"):
            self.go_next()
        elif key == "Left":
            self.go_prev()


class ListPage(QuizPage):
    PER_PAGE = 6

    def setup(self):
        self.page = 0
        self.pages = max(1, math.ceil(len(self.pool) / self.PER_PAGE))

    def progress(self):
        return (self.page + 1) / self.pages, f"Page {self.page + 1} of {self.pages}"

    def build_body(self, parent):
        start = self.page * self.PER_PAGE
        for card in self.pool[start:start + self.PER_PAGE]:
            label(parent, card["term"], theme.serif(18, "bold")).pack(anchor="w", pady=(14, 0))
            label(parent, card["definition"], theme.sans(13), theme.INK_SOFT,
                  wrap=700).pack(anchor="w", pady=(2, 0))

        row = tk.Frame(parent, bg=theme.PAPER)
        row.pack(anchor="w", pady=(26, 0))
        previous = button(row, "Previous", self.go_prev, "ghost")
        previous.pack(side="left", padx=(0, 12))
        if self.page == 0:
            previous.config(state="disabled")
        last = self.page == self.pages - 1
        button(row, "Finish" if last else "Next page", self.go_next).pack(side="left")

    def go_next(self):
        if self.page >= self.pages - 1:
            self.finish()
        else:
            self.page += 1
            self.render()

    def go_prev(self):
        self.page = max(0, self.page - 1)
        self.render()

    def on_key(self, key):
        if key == "Escape":
            self.end()
        elif key == "Right":
            self.go_next()
        elif key == "Left":
            self.go_prev()
