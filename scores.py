"""Saves quiz results to scores.json so progress is kept between sessions."""
import json
import time
from pathlib import Path

SCORE_FILE = Path(__file__).resolve().parent / "scores.json"


def _load():
    try:
        data = json.loads(SCORE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("history"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"history": []}


def _save(data):
    try:
        SCORE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass  # never crash the quiz because the score file can't be written


def best_percent(key, mode):
    """Best percentage so far for this module + mode (None if never played)."""
    results = [h["percent"] for h in _load()["history"]
               if h["key"] == key and h["mode"] == mode]
    return max(results) if results else None


def record(key, mode, points, total, best_streak, seconds):
    data = _load()
    percent = round(points / total * 100, 1) if total else 0.0
    data["history"].append({
        "date": time.strftime("%Y-%m-%d %H:%M"),
        "key": key,
        "mode": mode,
        "points": points,
        "total": total,
        "percent": percent,
        "streak": best_streak,
        "seconds": round(seconds),
    })
    _save(data)


def history():
    return _load()["history"]


def bests():
    """{(key, mode): best percent} for every module/mode played."""
    out = {}
    for h in history():
        k = (h["key"], h["mode"])
        out[k] = max(out.get(k, 0), h["percent"])
    return out


def reset():
    _save({"history": []})


def merge_history(entries):
    """Add sessions from another scores file, skipping any already saved.
    Returns how many were added."""
    data = _load()
    seen = {json.dumps(h, sort_keys=True) for h in data["history"]}
    added = 0
    for h in entries:
        if not isinstance(h, dict) or not {"key", "mode", "percent"} <= h.keys():
            continue
        marker = json.dumps(h, sort_keys=True)
        if marker not in seen:
            data["history"].append(h)
            seen.add(marker)
            added += 1
    _save(data)
    return added
