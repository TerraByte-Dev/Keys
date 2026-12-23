"""The songs that come with Keys, so there is something to play before you own a MIDI file.

Old tunes nobody owns, in arrangements written for this repository
(tools/arranger/starters.py and tree.py write the files). They are ordinary .mid files in
songs/, and opening one imports it into your library like any file you drop in: you can
rename it, loop it, read it as a sheet, or remove it and open it fresh.

Ordered easiest first. `learn` is what the song is for, in the words Home shows.
"""

from __future__ import annotations

import threading
from typing import Any

from . import config
from .scores import Library

FOLDER = "songs"

STARTERS: tuple[dict[str, Any], ...] = (
    {"id": "ode-to-joy", "file": "Ode to Joy.mid", "title": "Ode to Joy", "bars": 16,
     "learn": "The tune sits under five fingers. The left hand plays one key at a time."},
    {"id": "twinkle-twinkle", "file": "Twinkle Twinkle.mid", "title": "Twinkle Twinkle", "bars": 12,
     "learn": "Two keys in the left hand, and only one of them moves at a time."},
    {"id": "when-the-saints", "file": "When the Saints Go Marching In.mid",
     "title": "When the Saints Go Marching In", "bars": 32,
     "learn": "Three-note chords on the left. The tune comes in after the beat."},
    {"id": "o-christmas-tree", "file": "O Christmas Tree.mid", "title": "O Christmas Tree", "bars": 36,
     "learn": "A slow jazz waltz: swung off-beats over chords with sevenths."},
)

_lock = threading.Lock()


def listing(library: Library) -> list[dict[str, Any]]:
    """The songs, with the library id of each one you have already opened."""
    have = {m["starter"]: m["id"] for m in library.all() if m.get("starter")}
    return [{"id": s["id"], "title": s["title"], "bars": s["bars"], "learn": s["learn"],
             "score_id": have.get(s["id"], "")}
            for s in STARTERS if config.find_asset(FOLDER, s["file"]) is not None]


def open_one(library: Library, starter_id: str) -> dict[str, Any] | None:
    """The library entry for a starter, importing it the first time. None if there is none."""
    song = next((s for s in STARTERS if s["id"] == starter_id), None)
    path = config.find_asset(FOLDER, song["file"]) if song else None
    if path is None:
        library.last_error = "no such song"
        return None
    with _lock:         # a double click is one song, not two
        for meta in library.all():
            if meta.get("starter") == starter_id:
                return meta
        return library.add(song["file"], path.read_bytes(), starter=starter_id)
