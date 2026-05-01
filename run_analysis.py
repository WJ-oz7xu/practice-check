"""Small terminal entry point for testing the analysis core.

Run this before the Streamlit app if you want the fastest path to verifying
that the onset + pitch pipeline is working.
"""

from __future__ import annotations

import argparse

from src.core import analyze_performance_file
from src.exercise_library import EXERCISE_ORDER, list_exercises


def main() -> None:
    """Parse command-line arguments and print the analysis result."""
    exercise_title_by_slug = {exercise.slug: exercise.title for exercise in list_exercises()}
    parser = argparse.ArgumentParser(
        description="Analyze one monophonic audio file against a supported reference exercise."
    )
    parser.add_argument("audio_file", help="Path to a short WAV, MP3, or M4A recording.")
    parser.add_argument(
        "--exercise",
        default="c_major_five_note",
        choices=EXERCISE_ORDER,
        help="Reference exercise to compare against.",
    )
    args = parser.parse_args()

    result = analyze_performance_file(args.audio_file, exercise_slug=args.exercise)

    print(f"\nReference exercise: {exercise_title_by_slug[args.exercise]}")

    print("\nDetected notes:")
    if not result.detected_notes:
        print("  No stable notes detected.")
    else:
        for note in result.detected_notes:
            midi_text = "None" if note.midi is None else f"{note.midi:.2f}"
            print(
                f"  - {note.note_name:>4} | onset={note.onset_sec:.3f}s "
                f"| end={note.end_sec:.3f}s | midi={midi_text} "
                f"| conf={note.confidence:.2f}"
            )

    print("\nTop issue:")
    print(f"  {result.top_issue.message}")
    print(f"  Confidence: {result.top_issue.confidence:.2f}")

    print("\nCorrective drill:")
    print(f"  {result.corrective_drill}")


if __name__ == "__main__":
    main()
