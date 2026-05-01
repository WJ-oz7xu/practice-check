"""Regression tests for the reliable no-audio Practice Note Builder."""

from __future__ import annotations

import unittest

from src.practice_note_builder import (
    DIFFICULTY_OPTIONS,
    PRACTICE_AREAS,
    TIME_OPTIONS,
    build_practice_note,
    format_practice_note_markdown,
)


class PracticeNoteBuilderTest(unittest.TestCase):
    """Keep the rule-based builder deterministic and deployment-safe."""

    def test_all_difficulties_return_complete_note(self) -> None:
        required_fields = {
            "practice_area",
            "difficulty",
            "practice_time",
            "practice_focus",
            "why_this_matters",
            "try_this_next",
            "short_repetition_plan",
            "student_notes",
        }

        for difficulty in DIFFICULTY_OPTIONS:
            with self.subTest(difficulty=difficulty):
                note = build_practice_note(
                    practice_area=PRACTICE_AREAS[0],
                    difficulty=difficulty,
                    practice_time=TIME_OPTIONS[1],
                    student_notes="My sample observation.",
                )
                self.assertEqual(required_fields, set(note))
                self.assertEqual(note["difficulty"], difficulty)
                for field in required_fields - {"student_notes"}:
                    self.assertTrue(note[field])

    def test_unexpected_inputs_fall_back_to_safe_defaults(self) -> None:
        note = build_practice_note(
            practice_area="unknown area",
            difficulty="unknown difficulty",
            practice_time="99 minutes",
        )

        self.assertEqual(note["practice_area"], PRACTICE_AREAS[0])
        self.assertEqual(note["difficulty"], DIFFICULTY_OPTIONS[0])
        self.assertEqual(note["practice_time"], TIME_OPTIONS[1])
        self.assertEqual(note["student_notes"], "")

    def test_markdown_download_contains_core_sections(self) -> None:
        note = build_practice_note(
            practice_area=PRACTICE_AREAS[1],
            difficulty=DIFFICULTY_OPTIONS[-1],
            practice_time=TIME_OPTIONS[0],
            student_notes="Shape the top note more clearly.",
        )

        markdown = format_practice_note_markdown(note)

        self.assertIn("# Practice Check Note", markdown)
        self.assertIn("## Practice focus", markdown)
        self.assertIn("## Why this matters", markdown)
        self.assertIn("## Try this next", markdown)
        self.assertIn("## Short repetition plan", markdown)
        self.assertIn("Shape the top note more clearly.", markdown)
        self.assertTrue(markdown.endswith("\n"))


if __name__ == "__main__":
    unittest.main()
