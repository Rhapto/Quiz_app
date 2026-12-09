# Quiz Master (tkinter)

A desktop study app that runs fully offline. It uses only Python's built-in tkinter.

## Running it

You need Python 3.8 or newer with tkinter. On Linux, install it with `sudo apt install python3-tk`.

From this folder:

    python main_gui.py

## Your modules

Click **Load modules** and pick your modules folder. The layout is the same one the terminal app used:

    modules/
      Globalization/
        lesson_1.txt
      Pathfit/
        module_1.txt

Each subfolder is a subject. Each `.txt` file is a module. Each line is `term - definition`, and lines starting with `#` are ignored. The app remembers the folder you chose.

## Scores

Scores are saved to `scores.json`, in the same format as the terminal app. Your existing history is already included. On the **Scores and stats** screen you can export a copy, import a copy from another computer, or reset.

## Study modes

- **Type the answer**: read the definition and type the term. Hints cost half a point.
- **Multiple choice**: pick the term. Keys 1 to 4 work.
- **Flashcards**: flip each card. Missed cards come back until you know them.
- **Guided walkthrough**: term first, then the meaning. Practice only.
- **Show all terms**: browse every term, six at a time. Practice only.

Scored modes are saved. Walkthrough and browsing are not.

## Keys

| Key | Action |
|---|---|
| Arrow keys | Move between cards (walkthrough, browsing) |
| Enter | Check an answer or continue |
| 1 to 4 | Choose an option (multiple choice) |
| Space | Flip a card (flashcards) |
| 1 / 2 | I knew it / Not yet (flashcards, after flipping) |
| Escape | Go back, or end the session during a quiz |

## Files

- `main_gui.py` starts the app
- `app.py` is the main window and screen switching
- `screens.py` holds home, subjects, modules, modes, setup, results, stats, and load
- `quiz.py` holds the five study modes
- `widgets.py` holds the ruled index card, progress bar, score ring, and buttons
- `logic.py` holds the rules: grading, hints, and scoring. It has no interface code.
- `theme.py` holds the colors and fonts
- `module.py` and `scores.py` load modules and save scores

The old terminal files (`main.py`, `ui.py`, `quizer.py`, `sample.py`) are no longer needed.
