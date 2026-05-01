"""Small data models used across the prototype.

These dataclasses keep the code readable for a beginner. They make it clear
what shape each piece of information should have.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ExerciseNote:
    """One expected note inside the built-in exercise."""

    note_name: str
    midi: int
    start_sec: float
    duration_sec: float


@dataclass
class Exercise:
    """The reference exercise the user is expected to perform."""

    slug: str
    title: str
    tempo_bpm: int
    description: str
    notes: list[ExerciseNote]


@dataclass
class DetectedNote:
    """One note-like segment detected from the uploaded audio."""

    onset_sec: float
    end_sec: float
    midi: float | None
    note_name: str
    confidence: float
    voiced_fraction: float


@dataclass
class Issue:
    """The single issue the app chooses to show to the user."""

    kind: str
    message: str
    confidence: float
    note_index: int | None = None
    expected_note_name: str | None = None
    detected_note_name: str | None = None
    timing_error_ms: float | None = None
    pitch_error_cents: float | None = None


@dataclass
class AnalysisResult:
    """Full result returned by the analysis pipeline."""

    exercise: Exercise
    detected_notes: list[DetectedNote]
    top_issue: Issue
    corrective_drill: str
    debug: dict[str, object] = field(default_factory=dict)
