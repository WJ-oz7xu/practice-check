"""Rule-based no-audio practice-note generation.

Practice Note Builder exists for reliability: when audio analysis is noisy,
compressed, or mismatched, the app can still help a student choose one useful
next repetition without pretending to diagnose the recording.
"""

from __future__ import annotations

PRACTICE_AREAS = [
    "C major scale or pattern",
    "A minor scale or pattern",
    "Current lesson assignment",
    "Short repertoire or melodic excerpt",
    "Technique or warm-up",
]

DIFFICULTY_OPTIONS = [
    "Rushed timing",
    "Uneven rhythm",
    "Unstable pitch",
    "Unclear tone",
    "Tension / physical tightness",
    "Unclear note beginnings",
    "Difficult transition",
    "Phrase shape feels flat",
]

TIME_OPTIONS = ["3 minutes", "5 minutes", "10 minutes"]

_DIFFICULTY_TEMPLATES: dict[str, dict[str, str]] = {
    "Rushed timing": {
        "practice_focus": "Keep {area} inside a calmer pulse.",
        "why_this_matters": (
            "Rushing usually means your attention is arriving at the next note before the current "
            "one has fully spoken. A steadier pulse makes the line easier to trust."
        ),
        "try_this_next": (
            "Choose a tempo that feels almost too easy, breathe before the first note, and only "
            "speed up after three calm repetitions in a row."
        ),
    },
    "Uneven rhythm": {
        "practice_focus": "Make the spacing between notes feel even before adding speed.",
        "why_this_matters": (
            "Even spacing helps the listener hear direction and control. If the rhythm wobbles, "
            "the musical shape can feel uncertain even when the notes are correct."
        ),
        "try_this_next": (
            "Tap or count the rhythm first, perform it on one comfortable pitch, then restore the "
            "real notes without changing the pulse."
        ),
    },
    "Unstable pitch": {
        "practice_focus": "Let each pitch settle before moving to the next note.",
        "why_this_matters": (
            "Pitch stability keeps the exercise sounding intentional. When one note does not settle, "
            "the ear stops hearing the pattern as one clean gesture."
        ),
        "try_this_next": (
            "Pause on the least secure note, sing or play it gently, then connect just the note before "
            "and after it until the center feels clear."
        ),
    },
    "Unclear tone": {
        "practice_focus": "Aim for a more centered sound at the start and middle of each note.",
        "why_this_matters": (
            "A clear tone gives the ear something stable to follow. It also makes timing and pitch "
            "problems easier to notice honestly."
        ),
        "try_this_next": (
            "Play or sing softer than usual, listen for a clean beginning, and repeat only the first "
            "two or three notes until the sound feels consistent."
        ),
    },
    "Tension / physical tightness": {
        "practice_focus": "Reduce effort before asking for more accuracy or speed.",
        "why_this_matters": (
            "Tension can make timing, tone, and transitions less reliable. Releasing excess effort "
            "often improves control before any extra drilling is needed."
        ),
        "try_this_next": (
            "Stop if there is pain. Otherwise, reset your breath and shoulders, play the passage at a "
            "quiet dynamic, and notice whether the motion can feel smaller."
        ),
    },
    "Unclear note beginnings": {
        "practice_focus": "Clarify the start of each note so the line has cleaner edges.",
        "why_this_matters": (
            "Clear beginnings help you hear where each note belongs in time. Without them, practice "
            "can feel blurry even when the general shape is right."
        ),
        "try_this_next": (
            "Practice only the attacks: start each note, release, breathe, and restart. Then connect "
            "the notes while keeping the same clean beginnings."
        ),
    },
    "Difficult transition": {
        "practice_focus": "Shrink the problem to the smallest transition that breaks the flow.",
        "why_this_matters": (
            "Most messy passages have one small handoff or connection that causes the rest to unravel. "
            "Fixing that link saves practice time."
        ),
        "try_this_next": (
            "Loop only the two-note or two-beat connection that feels hardest. Add one note before and "
            "one note after only when the small version is steady."
        ),
    },
    "Phrase shape feels flat": {
        "practice_focus": "Choose one destination so the phrase has a clear direction.",
        "why_this_matters": (
            "A phrase needs a point of arrival. Without one, even correct notes can sound like a list "
            "instead of a musical thought."
        ),
        "try_this_next": (
            "Mark the note that feels like the arrival, sing or play toward it gently, then let the "
            "sound release after that point."
        ),
    },
}

_TIME_PLANS = {
    "3 minutes": (
        "30 seconds: name the target spot. 90 seconds: repeat the smallest useful fragment slowly. "
        "60 seconds: reconnect it to the full exercise and stop after one honest check."
    ),
    "5 minutes": (
        "1 minute: set the tempo or physical reset. 2 minutes: drill the smallest fragment. "
        "1 minute: place it back into context. 1 minute: record or listen once and decide the next focus."
    ),
    "10 minutes": (
        "2 minutes: warm up the exact motion or sound. 3 minutes: isolate the problem spot. "
        "3 minutes: rebuild the surrounding phrase. 2 minutes: record, listen, and write the next cue."
    ),
}


def build_practice_note(
    practice_area: str,
    difficulty: str,
    practice_time: str,
    student_notes: str = "",
) -> dict[str, str]:
    """Return one deterministic practice note from the student's own observation."""

    area = _safe_choice(practice_area, PRACTICE_AREAS, PRACTICE_AREAS[0])
    selected_difficulty = _safe_choice(difficulty, DIFFICULTY_OPTIONS, DIFFICULTY_OPTIONS[0])
    selected_time = _safe_choice(practice_time, TIME_OPTIONS, TIME_OPTIONS[1])
    template = _DIFFICULTY_TEMPLATES[selected_difficulty]

    return {
        "practice_area": area,
        "difficulty": selected_difficulty,
        "practice_time": selected_time,
        "practice_focus": template["practice_focus"].format(area=area),
        "why_this_matters": template["why_this_matters"],
        "try_this_next": template["try_this_next"],
        "short_repetition_plan": _TIME_PLANS[selected_time],
        "student_notes": student_notes.strip(),
    }


def _safe_choice(value: str, allowed_values: list[str], fallback: str) -> str:
    """Keep the builder deterministic even if a caller passes an unexpected value."""

    return value if value in allowed_values else fallback



def format_practice_note_markdown(note: dict[str, str]) -> str:
    """Format a generated practice note as a small markdown download."""

    lines = [
        "# Practice Check Note",
        "",
        f"**Practice area:** {note['practice_area']}",
        f"**What felt difficult:** {note['difficulty']}",
        f"**Available time:** {note['practice_time']}",
        "",
        "## Practice focus",
        note["practice_focus"],
        "",
        "## Why this matters",
        note["why_this_matters"],
        "",
        "## Try this next",
        note["try_this_next"],
        "",
        "## Short repetition plan",
        note["short_repetition_plan"],
    ]

    if note.get("student_notes"):
        lines.extend(["", "## Student note", note["student_notes"]])

    lines.extend(
        [
            "",
            "---",
            "Generated by Practice Check. This is a focused practice plan, not an automated diagnosis.",
        ]
    )
    return "\n".join(lines) + "\n"
