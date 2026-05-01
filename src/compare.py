"""Comparison logic for the prototype.

The comparison is intentionally simple:
- first check whether the take resembles the selected reference
- allow a reasonable octave shift for real student recordings
- align notes by position
- measure pitch and timing error
- choose one useful issue

The trust rule matters most: if the take does not match the chosen reference,
the app should say that instead of inventing a precise correction.
"""

from __future__ import annotations

import statistics

from src.models import DetectedNote, Exercise, Issue

PITCH_THRESHOLD_CENTS = 45.0
TIMING_THRESHOLD_MS = 150.0
REFERENCE_PITCH_MISMATCH_CENTS = 175.0
MIN_DURATION_RATIO = 0.45
MAX_DURATION_RATIO = 1.8
OCTAVE_SIZE_SEMITONES = 12
MAX_OCTAVE_SHIFT = 36


def choose_top_issue(
    exercise: Exercise,
    detected_notes: list[DetectedNote],
    debug: dict[str, object] | None = None,
) -> Issue:
    """Pick the single most useful issue to show to the user."""
    debug = debug or {}
    if not detected_notes:
        return Issue(
            kind="no_notes_detected",
            message="I could not trace a clear single-line melody in this recording.",
            confidence=0.9,
        )

    octave_shift = _estimate_octave_shift(exercise, detected_notes)
    debug["octave_shift_semitones"] = octave_shift

    mismatch_issue = _reference_mismatch_issue(exercise, detected_notes, debug, octave_shift)
    if mismatch_issue is not None:
        return mismatch_issue

    note_count_difference = len(detected_notes) - len(exercise.notes)
    candidates: list[tuple[float, Issue]] = []

    if note_count_difference != 0:
        severity = abs(note_count_difference) + 1.0
        expected_count = len(exercise.notes)
        heard_count = len(detected_notes)
        candidates.append(
            (
                severity,
                Issue(
                    kind="note_count_mismatch",
                    message=(
                        f"I expected {expected_count} clear notes for {exercise.title}, but I heard "
                        f"about {heard_count}. The exercise shape may need one cleaner pass."
                    ),
                    confidence=0.75,
                ),
            )
        )

    first_detected_onset = detected_notes[0].onset_sec
    first_expected_onset = exercise.notes[0].start_sec

    for note_index, (expected, detected) in enumerate(zip(exercise.notes, detected_notes)):
        relative_detected_onset = detected.onset_sec - first_detected_onset
        relative_expected_onset = expected.start_sec - first_expected_onset
        timing_error_ms = (relative_detected_onset - relative_expected_onset) * 1000.0
        timing_ratio = abs(timing_error_ms) / TIMING_THRESHOLD_MS

        if timing_ratio >= 1.0:
            direction = "late" if timing_error_ms > 0 else "early"
            candidates.append(
                (
                    timing_ratio,
                    Issue(
                        kind="timing",
                        message=(
                            f"The {_ordinal(note_index)} note arrived a little {direction}, "
                            "which loosened the steady pulse of the line."
                        ),
                        confidence=min(0.95, 0.55 + 0.1 * timing_ratio),
                        note_index=note_index,
                        expected_note_name=_scale_position_label(note_index),
                        detected_note_name=detected.note_name,
                        timing_error_ms=timing_error_ms,
                    ),
                )
            )

        if detected.midi is None:
            continue

        adjusted_expected_midi = expected.midi + octave_shift
        pitch_error_cents = (detected.midi - adjusted_expected_midi) * 100.0
        pitch_ratio = abs(pitch_error_cents) / PITCH_THRESHOLD_CENTS

        if pitch_ratio >= 1.0:
            direction = "high" if pitch_error_cents > 0 else "low"
            candidates.append(
                (
                    pitch_ratio,
                    Issue(
                        kind="pitch",
                        message=(
                            f"The {_ordinal(note_index)} note in the pattern settled a little too {direction}."
                        ),
                        confidence=min(0.98, 0.6 + 0.1 * pitch_ratio),
                        note_index=note_index,
                        expected_note_name=_scale_position_label(note_index),
                        detected_note_name=detected.note_name,
                        pitch_error_cents=pitch_error_cents,
                    ),
                )
            )

    if not candidates:
        return Issue(
            kind="no_obvious_issue",
            message=f"This take sounded broadly steady and in tune for the selected {exercise.title} pattern.",
            confidence=0.6,
        )

    _, top_issue = max(candidates, key=lambda item: item[0])
    return top_issue


def _reference_mismatch_issue(
    exercise: Exercise,
    detected_notes: list[DetectedNote],
    debug: dict[str, object],
    octave_shift: int,
) -> Issue | None:
    """Avoid confident feedback when the take does not resemble the selected reference."""
    expected_count = len(exercise.notes)
    detected_count = len(detected_notes)
    note_count_difference = detected_count - expected_count

    if abs(note_count_difference) >= _large_count_mismatch_threshold(expected_count):
        return _build_reference_mismatch_issue(exercise, confidence=0.9)

    expected_span = _exercise_span_sec(exercise)
    detected_span = max(0.0, detected_notes[-1].end_sec - detected_notes[0].onset_sec)
    if expected_span > 0 and detected_span > 0:
        duration_ratio = detected_span / expected_span
        if duration_ratio < MIN_DURATION_RATIO or duration_ratio > MAX_DURATION_RATIO:
            return _build_reference_mismatch_issue(exercise, confidence=0.85)

    audio_duration = float(debug.get("audio_duration_sec", 0.0) or 0.0)
    if audio_duration and expected_span and audio_duration > expected_span * 2.6 and detected_count > expected_count:
        return _build_reference_mismatch_issue(exercise, confidence=0.82)

    comparable_pairs = [
        (expected, detected)
        for expected, detected in zip(exercise.notes, detected_notes)
        if detected.midi is not None
    ]
    if len(comparable_pairs) >= max(3, expected_count // 2):
        large_pitch_misses = sum(
            1
            for expected, detected in comparable_pairs
            if abs((detected.midi or 0.0) - (expected.midi + octave_shift)) * 100.0
            >= REFERENCE_PITCH_MISMATCH_CENTS
        )
        if large_pitch_misses >= max(3, round(len(comparable_pairs) * 0.5)):
            return _build_reference_mismatch_issue(exercise, confidence=0.84)

    return None


def _estimate_octave_shift(exercise: Exercise, detected_notes: list[DetectedNote]) -> int:
    """Find the octave transposition that best aligns the detected line with the reference."""
    comparable_pairs = [
        (expected, detected)
        for expected, detected in zip(exercise.notes, detected_notes)
        if detected.midi is not None
    ]
    if len(comparable_pairs) < max(3, len(exercise.notes) // 2):
        return 0

    candidate_shifts = range(-MAX_OCTAVE_SHIFT, MAX_OCTAVE_SHIFT + 1, OCTAVE_SIZE_SEMITONES)
    best_shift = min(
        candidate_shifts,
        key=lambda shift: statistics.mean(
            abs((detected.midi or 0.0) - (expected.midi + shift)) for expected, detected in comparable_pairs
        ),
    )
    return int(best_shift)


def _build_reference_mismatch_issue(exercise: Exercise, confidence: float) -> Issue:
    """Create the student-facing mismatch issue used across the app."""
    return Issue(
        kind="reference_mismatch",
        message=(
            f"This take may not match {exercise.title} closely enough for reliable feedback. "
            "Try choosing the matching exercise or uploading a shorter, cleaner take."
        ),
        confidence=confidence,
    )


def _large_count_mismatch_threshold(expected_count: int) -> int:
    """Return how many missing or extra notes makes the reference unreliable."""
    return max(2, round(expected_count * 0.35))


def _exercise_span_sec(exercise: Exercise) -> float:
    """Return the notated duration of the selected reference exercise."""
    first_note = exercise.notes[0]
    last_note = exercise.notes[-1]
    return (last_note.start_sec + last_note.duration_sec) - first_note.start_sec


def _scale_position_label(index: int) -> str:
    """Return a musically useful position label without over-focusing on octave."""
    return f"pattern note {index + 1}"


def _ordinal(index: int) -> str:
    """Return a human-friendly position label."""
    labels = [
        "first",
        "second",
        "third",
        "fourth",
        "fifth",
        "sixth",
        "seventh",
        "eighth",
        "ninth",
        "tenth",
        "eleventh",
        "twelfth",
        "thirteenth",
        "fourteenth",
        "fifteenth",
    ]
    if 0 <= index < len(labels):
        return labels[index]
    return f"note {index + 1}"
