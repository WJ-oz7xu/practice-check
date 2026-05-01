"""Generate a built-in demo recording for the Streamlit app.

The sample is synthetic on purpose:
- it is deterministic
- it ships with the app
- it demonstrates one clear issue without needing user input
"""

from __future__ import annotations

import io

import numpy as np
import soundfile as sf

from src.models import Exercise

DEMO_SAMPLE_RATE = 22050
LEAD_IN_SEC = 0.15
TONE_PORTION = 0.78


def build_demo_sample_wav(exercise: Exercise) -> tuple[bytes, str]:
    """Return demo audio bytes plus a plain-language description.

    The third note is intentionally moved down by one semitone so the app
    can demonstrate the kind of focused feedback it gives.
    """

    total_duration = LEAD_IN_SEC + exercise.notes[-1].start_sec + exercise.notes[-1].duration_sec + 0.4
    audio = np.zeros(int(total_duration * DEMO_SAMPLE_RATE), dtype=np.float32)

    for note_index, note in enumerate(exercise.notes):
        start_sec = LEAD_IN_SEC + note.start_sec
        tone_duration_sec = note.duration_sec * TONE_PORTION
        start_sample = int(start_sec * DEMO_SAMPLE_RATE)
        tone_samples = int(tone_duration_sec * DEMO_SAMPLE_RATE)

        midi_value = note.midi - 1 if note_index == 2 else note.midi
        tone = synthesize_note_tone(midi_value, tone_samples, DEMO_SAMPLE_RATE)
        audio[start_sample : start_sample + tone_samples] += tone

    peak = float(np.max(np.abs(audio))) or 1.0
    normalized_audio = 0.8 * (audio / peak)

    buffer = io.BytesIO()
    sf.write(buffer, normalized_audio, DEMO_SAMPLE_RATE, format="WAV", subtype="PCM_16")

    description = (
        f"This generated {exercise.title} take includes one slightly low note so you can hear the style "
        "of feedback before uploading your own recording."
    )
    return buffer.getvalue(), description


def synthesize_note_tone(midi_value: float, tone_samples: int, sample_rate: int) -> np.ndarray:
    """Create a simple hummed-like tone with a soft attack and release."""

    time_axis = np.arange(tone_samples, dtype=np.float32) / sample_rate
    frequency = 440.0 * (2.0 ** ((midi_value - 69.0) / 12.0))

    fundamental = np.sin(2.0 * np.pi * frequency * time_axis)
    second_harmonic = 0.35 * np.sin(2.0 * np.pi * frequency * 2.0 * time_axis)
    third_harmonic = 0.15 * np.sin(2.0 * np.pi * frequency * 3.0 * time_axis)

    attack_samples = max(1, int(0.04 * sample_rate))
    release_samples = max(1, int(0.08 * sample_rate))
    sustain_samples = max(1, tone_samples - attack_samples - release_samples)

    attack = np.linspace(0.0, 1.0, attack_samples, endpoint=False, dtype=np.float32)
    sustain = np.ones(sustain_samples, dtype=np.float32)
    release = np.linspace(1.0, 0.0, release_samples, endpoint=True, dtype=np.float32)
    envelope = np.concatenate([attack, sustain, release])[:tone_samples]

    return 0.45 * (fundamental + second_harmonic + third_harmonic) * envelope
