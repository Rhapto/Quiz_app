"""Reusable pieces: index cards, bars, rings, buttons, decorations, and a scrollable frame."""
import tkinter as tk

import theme


class IndexCard(tk.Canvas):
    """A ruled index card. Text wraps, and the card grows to fit it."""

    MIN_HEIGHT = 170
    PAD_LEFT = 62
    PAD_RIGHT = 30

    def __init__(self, parent, width=600):
        super().__init__(parent, width=width, height=self.MIN_HEIGHT,
                         bg=theme.BG, highlightthickness=0)
        self._question = ""
        self._text = ""
        self._term_style = False
        self._scale = 1.0
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, question, text, term_style=False):
        self._question = question
        self._text = text
        self._term_style = term_style
        self.redraw()

    def set_scale(self, scale):
        """Squeeze or stretch the card sideways (used for the flip).
        Returns False if the card no longer exists."""
        self._scale = scale
        try:
            self.redraw()
        except tk.TclError:
            return False
        return True

    def redraw(self):
        self.delete("all")
        full_w = self.winfo_width()
        if full_w <= 1:
            full_w = int(self.cget("width"))
        card_w = max(4, int((full_w - 8) * self._scale))
        x0 = (full_w - card_w) // 2
        x1 = x0 + card_w
        text_w = max(20, card_w - self.PAD_LEFT - self.PAD_RIGHT)

        y = 26
        if self._question:
            q = self.create_text(x0 + self.PAD_LEFT, y, text=self._question, anchor="nw",
                                 width=text_w, fill=theme.CARD_MUTED, font=theme.sans(11, "bold"))
            y = (self.bbox(q) or (0, 0, 0, y))[3] + 16

        main_font = theme.serif(26, "bold") if self._term_style else theme.serif(18)
        t = self.create_text(x0 + self.PAD_LEFT, y, text=self._text, anchor="nw",
                             width=text_w, fill=theme.CARD_INK, font=main_font)
        bottom = (self.bbox(t) or (0, 0, 0, y))[3]
        height = max(self.MIN_HEIGHT, bottom + 34)
        if int(self.cget("height")) != height:
            self.config(height=height)
        self._draw_paper(x0, x1, height)

    def _draw_paper(self, x0, x1, height):
        items = [self.create_rectangle(x0, 4, x1, height - 4, fill=theme.CARD,
                                       outline=theme.RULE)]
        for y in range(44, height - 4, 34):
            items.append(self.create_line(x0 + 1, y, x1 - 1, y, fill=theme.RULE_LINE))
        items.append(self.create_line(x0 + 44, 4, x0 + 44, height - 4, fill=theme.MARGIN, width=1))
        for item in reversed(items):
            self.tag_lower(item)


class Bar(tk.Canvas):
    """A thin progress bar."""

    def __init__(self, parent, height=8, width=200, color=theme.ACCENT, bg=theme.BG):
        super().__init__(parent, height=height, width=width, bg=bg, highlightthickness=0)
        self._fraction = 0.0
        self._color = color
        self.bind("<Configure>", lambda e: self._draw())

    def set(self, fraction):
        self._fraction = max(0.0, min(1.0, fraction))
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width()
        if w <= 1:
            w = int(self.cget("width"))
        h = int(self.cget("height"))
        self.create_rectangle(0, 0, w, h, fill=theme.RULE, outline="")
        self.create_rectangle(0, 0, int(w * self._fraction), h, fill=self._color, outline="")


class Ring(tk.Canvas):
    """A circular score gauge."""

    def __init__(self, parent, size=170):
        super().__init__(parent, width=size, height=size, bg=theme.BG, highlightthickness=0)
        self.size = size

    def show(self, percent, color=theme.ACCENT):
        self.delete("all")
        pad = 10
        box = (pad, pad, self.size - pad, self.size - pad)
        self.create_arc(*box, start=90, extent=-359.9, style="arc",
                        outline=theme.RULE, width=12)
        pct = max(0.0, min(100.0, percent))
        if pct > 0:
            extent = -359.9 if pct >= 100 else -360.0 * pct / 100
            self.create_arc(*box, start=90, extent=extent, style="arc",
                            outline=color, width=12)
        self.create_text(self.size / 2, self.size / 2, text=f"{round(percent)}%",
                         font=theme.serif(28, "bold"), fill=theme.INK)


class Banner(tk.Canvas):
    """A strip of zigzag triangles along the top of the window."""

    HEIGHT = 18

    def __init__(self, parent):
        super().__init__(parent, height=self.HEIGHT, bg=theme.BG, highlightthickness=0)
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        self.delete("all")
        width = self.winfo_width() or 900
        size = 18
        for i, x in enumerate(range(0, width + size, size)):
            color = theme.BAND[i % len(theme.BAND)]
            self.create_polygon(x, 0, x + size, 0, x + size / 2, self.HEIGHT,
                                fill=color, outline="")


class ColorDots(tk.Canvas):
    """A row of coloured dots, one per study mode."""

    def __init__(self, parent, colors, radius=7, gap=26):
        width = len(colors) * gap
        super().__init__(parent, width=width, height=radius * 2 + 4, bg=theme.BG,
                         highlightthickness=0)
        for i, color in enumerate(colors):
            x = radius + 2 + i * gap
            self.create_oval(x - radius, 2, x + radius, 2 + radius * 2, fill=color, outline="")


class ScrollFrame(tk.Frame):
    """A frame that scrolls vertically. Put widgets inside `.inner`."""

    def __init__(self, parent, height=None, bg=theme.BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, height=height or 1)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfigure(self._window, width=e.width))
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.canvas.bind("<Enter>", self._wheel_on)
        self.canvas.bind("<Leave>", self._wheel_off)

    def _wheel_on(self, _event):
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self.canvas.bind_all("<Button-4>", self._on_wheel)
        self.canvas.bind_all("<Button-5>", self._on_wheel)

    def _wheel_off(self, _event):
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(sequence)

    def _on_wheel(self, event):
        if event.num == 4:
            step = -1
        elif event.num == 5:
            step = 1
        else:
            step = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(step, "units")


def button(parent, text, command, style="primary"):
    primary = style == "primary"
    bg = theme.ACCENT if primary else theme.SURFACE
    fg = theme.BG if primary else theme.INK
    hover = theme.ACCENT_HI if primary else theme.GHOST_HOVER
    btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                    activebackground=hover, activeforeground=fg,
                    disabledforeground=theme.INK_SOFT, relief="flat", bd=0,
                    padx=18, pady=9, font=theme.sans(12, "bold"), cursor="hand2",
                    highlightthickness=2,
                    highlightbackground=theme.BG if primary else theme.ACCENT_HI,
                    highlightcolor=theme.FOCUS, takefocus=1)
    btn.bind("<Enter>", lambda e: btn.config(bg=hover) if btn["state"] != "disabled" else None)
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


def row_button(parent, text, command):
    return tk.Button(parent, text=text, command=command, anchor="w", justify="left",
                     bg=theme.CARD, fg=theme.CARD_INK, activebackground=theme.CARD_HOVER,
                     activeforeground=theme.CARD_INK, disabledforeground=theme.CARD_INK,
                     relief="flat", bd=0, padx=18, pady=14, font=theme.serif(15, "bold"),
                     cursor="hand2", highlightthickness=0, takefocus=1)


def striped(parent, color):
    """A row with a coloured stripe on its left. Returns (outer, inner)."""
    outer = tk.Frame(parent, bg=theme.BG)
    tk.Frame(outer, width=8, bg=color).pack(side="left", fill="y")
    inner = tk.Frame(outer, bg=theme.BG)
    inner.pack(side="left", fill="both", expand=True, padx=(8, 0))
    return outer, inner


def label(parent, text, font, color=theme.INK, wrap=0, bg=theme.BG):
    return tk.Label(parent, text=text, font=font, fg=color, bg=bg, justify="left",
                    anchor="w", wraplength=wrap)
