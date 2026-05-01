"""High-level pipeline for the prototype.

This file stitches together:
- exercise loading
- audio analysis
- comparison
- feedback generation

The rest of the app should call this one function.
"""

from __future__ import annotations

from pathlib import Path

from src.audio_analysis import detect_notes
from src.compare import choose_top_issue
from src.exercise_library import load_exercise
from src.feedback import build_corrective_drill
from src.models import AnalysisResult


def analyze_performance_file(
    audio_path: str | Path,
    exercise_slug: str = "c_major_five_note",
) -> AnalysisResult:
    """Run the full analysis pipeline on one uploaded file."""
    exercise = load_exercise(exercise_slug)
    detected_notes, debug = detect_notes(
        audio_path=audio_path,
        expected_note_count=len(exercise.notes),
    )
    top_issue = choose_top_issue(exercise, detected_notes, debug)
    corrective_drill = build_corrective_drill(exercise, top_issue)

    debug["exercise_slug"] = exercise.slug
    debug["reference_notes"] = [note.note_name for note in exercise.notes]

    return AnalysisResult(
        exercise=exercise,
        detected_notes=detected_notes,
        top_issue=top_issue,
        corrective_drill=corrective_drill,
        debug=debug,
    )
