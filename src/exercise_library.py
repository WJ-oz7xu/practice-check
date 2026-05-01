"""Loads the built-in reference exercises for the prototype.

Exercises live as JSON so a music student can read and edit the reference
patterns without needing to change the analysis code.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.models import Exercise, ExerciseNote

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXERCISE_DIR = PROJECT_ROOT / "data" / "exercises"
EXERCISE_ORDER = [
    "c_major_five_note",
    "c_major_five_note_descending",
    "c_major_one_octave_scale",
    "c_major_one_octave_descending",
    "c_major_one_octave_up_down",
    "a_minor_natural",
    "a_minor_natural_descending",
    "a_minor_natural_up_down",
    "a_minor_harmonic",
    "a_minor_harmonic_descending",
    "a_minor_harmonic_up_down",
    "a_minor_melodic",
    "a_minor_melodic_descending",
    "a_minor_melodic_up_down",
]


def load_exercise(slug: str = "c_major_five_note") -> Exercise:
    """Load one exercise definition from disk."""
    exercise_path = EXERCISE_DIR / f"{slug}.json"
    if not exercise_path.exists():
        raise FileNotFoundError(f"Exercise file not found: {exercise_path}")

    data = json.loads(exercise_path.read_text())
    notes = [
        ExerciseNote(
            note_name=note["note_name"],
            midi=int(note["midi"]),
            start_sec=float(note["start_sec"]),
            duration_sec=float(note["duration_sec"]),
        )
        for note in data["notes"]
    ]

    return Exercise(
        slug=data["slug"],
        title=data["title"],
        tempo_bpm=int(data["tempo_bpm"]),
        description=data["description"],
        notes=notes,
    )


def list_exercises() -> list[Exercise]:
    """Return the small supported exercise set in a predictable order."""
    return [load_exercise(slug) for slug in EXERCISE_ORDER]
