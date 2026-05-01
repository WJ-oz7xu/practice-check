"""Broad practice guidance for short melodic lines without a fixed reference.

This module is intentionally modest. Without a score or selected exercise, the
app cannot say whether a note is right or wrong. It can only point out general
practice signals such as clarity, phrase length, steadiness, and large leaps.
"""

from __future__ import annotations

from pathlib import Path

from src.audio_analysis import detect_notes
from src.models import DetectedNote

MAX_FREEFORM_NOTES = 24
MAX_FREEFORM_DURATION_SEC = 22.0
LOW_CONFIDENCE_THRESHOLD = 0.55
LOW_VOICED_FRACTION_THRESHOLD = 0.45
UNEVEN_TIMING_CV = 0.42
LARGE_LEAP_SEMITONES = 7.0


def analyze_freeform_file(audio_path: str | Path) -> dict[str, object]:
    """Analyze a short melody without a reference and return one practice focus."""
    detected_notes, debug = detect_notes(audio_path=audio_path, expected_note_count=None)
    focus = choose_freeform_focus(detected_notes, debug)
    return {
        "detected_notes": detected_notes,
        "focus": focus,
        "debug": debug,
    }


def choose_freeform_focus(detected_notes: list[DetectedNote], debug: dict[str, object]) -> dict[str, str]:
    """Choose one broad, non-score-based practice suggestion."""
    if len(detected_notes) < 3:
        return {
            "tone": "reset",
            "title": "Make the musical idea easier to hear first.",
            "message": "The recording was not clear enough for even broad guidance yet.",
            "why": "A clearer short take gives the ear something specific to improve instead of guessing through noise.",
            "next_step": "Record 3 to 5 notes with a single clean sound, leaving a little silence before and after the phrase.",
        }

    active_duration = _active_duration(detected_notes, debug)
    if len(detected_notes) > MAX_FREEFORM_NOTES or active_duration > MAX_FREEFORM_DURATION_SEC:
        return {
            "tone": "reset",
            "title": "Choose a smaller musical thought.",
            "message": "This phrase is long enough that a single broad cue would be hard to choose responsibly.",
            "why": "Shorter excerpts make practice faster because you can repeat the exact spot that needs attention.",
            "next_step": "Trim this to one breath or one 4 to 8 note idea, then listen again for a more focused practice note.",
        }

    average_confidence = _average(note.confidence for note in detected_notes)
    average_voiced_fraction = _average(note.voiced_fraction for note in detected_notes)
    if average_confidence < LOW_CONFIDENCE_THRESHOLD or average_voiced_fraction < LOW_VOICED_FRACTION_THRESHOLD:
        return {
            "tone": "caution",
            "title": "Start by listening for a more stable tone.",
            "message": "The sound suggests tone or recording clarity may be the first thing to stabilize.",
            "why": "When the tone wobbles or fades, it becomes hard to tell whether the issue is pitch, timing, or recording quality.",
            "next_step": "Repeat the phrase on a comfortable hum or vowel, slower than tempo, and aim for each note to settle before moving on.",
        }

    timing_cv = _timing_cv(detected_notes)
    if timing_cv > UNEVEN_TIMING_CV:
        return {
            "tone": "focus",
            "title": "Listen for steadier note beginnings.",
            "message": "The note starts may be uneven enough to make the phrase feel less intentional.",
            "why": "Cleaner entrances help the listener understand the shape before they judge speed or expression.",
            "next_step": "Tap the rhythm once, then sing the same line on one pitch before bringing the melody back.",
        }

    largest_leap = _largest_interval(detected_notes)
    if largest_leap >= LARGE_LEAP_SEMITONES:
        return {
            "tone": "focus",
            "title": "Give the biggest leap its own repetition.",
            "message": "The line appears to include a larger jump that may deserve slower aim before the full phrase.",
            "why": "Leaps often need a different kind of preparation than stepwise motion: the ear has to hear the destination early.",
            "next_step": "Find the widest jump, sing the note before it and the note after it as half notes, then reconnect the full phrase.",
        }

    contour_changes = _contour_change_count(detected_notes)
    if contour_changes >= max(3, len(detected_notes) // 2):
        return {
            "tone": "focus",
            "title": "Simplify the contour before adding speed.",
            "message": "The direction seems to change often, so the phrase may need a clearer sense of where it is going.",
            "why": "A busy contour is easier to memorize and control when you know which note is the high point and where the line relaxes.",
            "next_step": "Mark the highest note, sing toward it once, then repeat the phrase with that arrival point in mind.",
        }

    return {
        "tone": "good",
        "title": "The short line was traceable.",
        "message": "Nothing broad stood out strongly enough to demand a reset.",
        "why": "When a take is basically clear, the best use of time is to make the next repetition more intentional rather than hunt for flaws.",
        "next_step": "Repeat the same phrase once more with a deliberate dynamic shape, then compare whether the second take feels more directed.",
    }


def note_path(detected_notes: list[DetectedNote]) -> str:
    """Return a compact detected note path for display."""
    if not detected_notes:
        return "No stable note path detected."
    return " - ".join(note.note_name for note in detected_notes)


def _active_duration(detected_notes: list[DetectedNote], debug: dict[str, object]) -> float:
    """Estimate the duration of the traceable phrase."""
    active_start = float(debug.get("active_start_sec", detected_notes[0].onset_sec) or detected_notes[0].onset_sec)
    active_end = float(debug.get("active_end_sec", detected_notes[-1].end_sec) or detected_notes[-1].end_sec)
    return max(0.0, active_end - active_start)


def _timing_cv(detected_notes: list[DetectedNote]) -> float:
    """Return coefficient of variation for note starts."""
    if len(detected_notes) < 4:
        return 0.0

    gaps = [
        detected_notes[index + 1].onset_sec - detected_notes[index].onset_sec
        for index in range(len(detected_notes) - 1)
    ]
    mean_gap = _average(gaps)
    if mean_gap <= 0:
        return 0.0

    variance = _average((gap - mean_gap) ** 2 for gap in gaps)
    return (variance**0.5) / mean_gap


def _largest_interval(detected_notes: list[DetectedNote]) -> float:
    """Return the largest adjacent pitch movement in semitones."""
    midi_values = [note.midi for note in detected_notes if note.midi is not None]
    if len(midi_values) < 2:
        return 0.0
    return max(abs(midi_values[index + 1] - midi_values[index]) for index in range(len(midi_values) - 1))


def _contour_change_count(detected_notes: list[DetectedNote]) -> int:
    """Count how often the pitch direction changes."""
    midi_values = [note.midi for note in detected_notes if note.midi is not None]
    if len(midi_values) < 3:
        return 0

    directions: list[int] = []
    for index in range(len(midi_values) - 1):
        difference = midi_values[index + 1] - midi_values[index]
        if abs(difference) < 0.5:
            continue
        directions.append(1 if difference > 0 else -1)

    return sum(1 for index in range(len(directions) - 1) if directions[index] != directions[index + 1])


def _average(values: object) -> float:
    """Compute a small average without pulling in more dependencies."""
    value_list = [float(value) for value in values]
    if not value_list:
        return 0.0
    return sum(value_list) / len(value_list)
