"""Maps the chosen issue into one simple corrective drill.

This is deliberately rule-based. Fixed templates are easier to understand and
more reliable than trying to generate pedagogy dynamically in v0.
"""

from __future__ import annotations

from src.models import Exercise, Issue


def build_corrective_drill(exercise: Exercise, issue: Issue) -> str:
    """Return one short drill based on the chosen issue."""
    if issue.kind == "pitch" and issue.note_index is not None:
        drill_notes = _neighboring_notes(exercise, issue.note_index)
        return (
            f"Sing {' - '.join(drill_notes)} slowly as half notes for 4 calm repetitions. "
            f"Let {issue.expected_note_name} settle before you move away from it, then return to {exercise.title} once."
        )

    if issue.kind == "timing" and issue.note_index is not None:
        return (
            f"Set a slow pulse at 50 BPM. Clap 4 steady beats, then sing {exercise.title} once and let "
            f"{issue.expected_note_name} meet the pulse cleanly. Repeat that cycle 4 times."
        )

    if issue.kind == "note_count_mismatch":
        expected_count = len(exercise.notes)
        return (
            f"Slow {exercise.title} down and give each note one calm, separate beat. Aim for {expected_count} "
            "clear note beginnings before you worry about anything else."
        )

    if issue.kind == "reference_mismatch":
        return (
            "First, choose the reference that matches what you recorded. Then make one clean take with only that "
            "exercise, leaving a little silence before and after the line."
        )

    if issue.kind == "no_notes_detected":
        return (
            "Make one cleaner take with a single clear voice and less room noise. Humming one note at a time "
            "is the simplest reset before trying the full exercise again."
        )

    return (
        f"Repeat {exercise.title} twice more at the same tempo with the same relaxed sound. If both repetitions "
        "stay settled, raise the tempo slightly and keep going."
    )


def _neighboring_notes(exercise: Exercise, center_index: int) -> list[str]:
    """Return a small local note window around the problem note."""
    left_index = max(0, center_index - 1)
    right_index = min(len(exercise.notes) - 1, center_index + 1)
    return [exercise.notes[index].note_name for index in range(left_index, right_index + 1)]
