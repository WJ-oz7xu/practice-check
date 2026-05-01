"""Regression tests for guided reference matching.

These tests focus on trust: octave differences should not be treated as a bad
reference match, but genuinely mismatched exercise lengths should still warn.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from src.core import analyze_performance_file
from src.demo_sample import DEMO_SAMPLE_RATE, LEAD_IN_SEC, TONE_PORTION, build_demo_sample_wav, synthesize_note_tone
from src.exercise_library import load_exercise, list_exercises


class GuidedMatchingTests(unittest.TestCase):
    def test_c_major_scale_matches_in_written_octave(self) -> None:
        path = _write_clean_sample("c_major_one_octave_scale", octave_shift=0)
        try:
            result = analyze_performance_file(path, exercise_slug="c_major_one_octave_scale")
        finally:
            path.unlink(missing_ok=True)

        self.assertNotEqual(result.top_issue.kind, "reference_mismatch")
        self.assertEqual(result.debug.get("octave_shift_semitones"), 0)

    def test_c_major_scale_matches_one_octave_lower(self) -> None:
        path = _write_clean_sample("c_major_one_octave_scale", octave_shift=-12)
        try:
            result = analyze_performance_file(path, exercise_slug="c_major_one_octave_scale")
        finally:
            path.unlink(missing_ok=True)

        self.assertNotEqual(result.top_issue.kind, "reference_mismatch")
        self.assertEqual(result.debug.get("octave_shift_semitones"), -12)

    def test_short_five_note_take_still_warns_against_one_octave_reference(self) -> None:
        path = _write_clean_sample("c_major_five_note", octave_shift=0)
        try:
            result = analyze_performance_file(path, exercise_slug="c_major_one_octave_scale")
        finally:
            path.unlink(missing_ok=True)

        self.assertEqual(result.top_issue.kind, "reference_mismatch")

    def test_guided_demo_samples_still_analyze(self) -> None:
        for exercise in list_exercises():
            with self.subTest(exercise=exercise.slug):
                audio_bytes, _ = build_demo_sample_wav(exercise)
                with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                    temp_file.write(audio_bytes)
                    path = Path(temp_file.name)
                try:
                    result = analyze_performance_file(path, exercise_slug=exercise.slug)
                finally:
                    path.unlink(missing_ok=True)

                self.assertGreater(len(result.detected_notes), 0)
                self.assertNotEqual(result.top_issue.kind, "reference_mismatch")


def _write_clean_sample(exercise_slug: str, octave_shift: int) -> Path:
    """Create a simple synthetic WAV for one exercise without intentional mistakes."""
    exercise = load_exercise(exercise_slug)
    total_duration = LEAD_IN_SEC + exercise.notes[-1].start_sec + exercise.notes[-1].duration_sec + 0.4
    audio = np.zeros(int(total_duration * DEMO_SAMPLE_RATE), dtype=np.float32)

    for note in exercise.notes:
        start_sec = LEAD_IN_SEC + note.start_sec
        tone_duration_sec = note.duration_sec * TONE_PORTION
        start_sample = int(start_sec * DEMO_SAMPLE_RATE)
        tone_samples = int(tone_duration_sec * DEMO_SAMPLE_RATE)
        tone = synthesize_note_tone(note.midi + octave_shift, tone_samples, DEMO_SAMPLE_RATE)
        audio[start_sample : start_sample + tone_samples] += tone

    peak = float(np.max(np.abs(audio))) or 1.0
    normalized_audio = 0.8 * (audio / peak)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
        sf.write(temp_file.name, normalized_audio, DEMO_SAMPLE_RATE, format="WAV", subtype="PCM_16")
        return Path(temp_file.name)


if __name__ == "__main__":
    unittest.main()
