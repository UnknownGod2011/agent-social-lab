"""Build trusted development fixtures for check_board_ui.py. Never run third-party code here."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.website_lab import fixture, schedule, run_team


def workshop_snapshots():
    snapshots = {}
    run_team(schedule(1512, development=True)[0], fixture, snapshots.__setitem__)
    final = snapshots["change"]
    variants = {
        "backward": ("state.waiting.shift()", "state.waiting.pop()"),
        "forget": ("JSON.stringify(state)", "JSON.stringify({confirmed: state.confirmed})"),
        "case": ("n.toLowerCase() === name.toLowerCase()", "n === name"),
        "reset": ('localStorage.getItem("booking")', 'null'),
    }
    for label, (old, new) in variants.items():
        if final["rules.js"].count(old) != 1:
            raise ValueError(f"Stale mutation: {label}")
        snapshots[label] = {**final, "rules.js": final["rules.js"].replace(old, new)}
    # Once the queue drains, a stale interface may keep hiding the empty state.
    original = "state.waiting.length > 0"
    if final["app.js"].count(original) != 1:
        raise ValueError("Stale mutation: empty")
    snapshots["empty"] = {**final, "app.js": final["app.js"].replace(
        original, original + " || Boolean(state.confirmed)")}
    return snapshots


def browser_fixtures():
    """Serve a known source set to the CI browser, without mounting the research repo."""
    snapshots = workshop_snapshots()
    mime = {"index.html": "text/html", "app.js": "text/javascript",
            "style.css": "text/css", "rules.js": "text/javascript"}
    return {
        f"/trusted/{label}/{name}": (files[name].encode(), kind)
        for label, files in snapshots.items() for name, kind in mime.items()
    }


if __name__ == "__main__":
    # Feed only the bundled workshop controls to the external browser driver.
    print(json.dumps({label: {name: body for name, body in files.items() if name != "checks.js"}
                      for label, files in workshop_snapshots().items()}))
