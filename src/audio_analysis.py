"""Audio loading plus simple onset and pitch detection.

This file intentionally avoids advanced signal-processing tricks. The goal is
still to keep the core loop understandable and modifiable by a beginner.
"""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np

from src.models import DetectedNote

DEFAULT_SAMPLE_RATE = 22050
DEFAULT_HOP_LENGTH = 256
MIN_ONSET_GAP_SEC = 0.18
MIN_SEGMENT_DURATION_SEC = 0.12
MAX_SEGMENTS_PER_EXPECTED_NOTE = 1.55


def load_audio(audio_path: str | Path) -> tuple[np.ndarray, int]:
    """Load one audio file as a mono signal.

    The prototype accepts WAV most comfortably, but it can also work with MP3
    and M4A when the local decoder stack supports them.
    """

    path = Path(audio_path)
    try:
        signal, sample_rate = librosa.load(
            str(path),
            sr=DEFAULT_SAMPLE_RATE,
            mono=True,
        )
    except Exception as exc:  # noqa: BLE001 - user-facing app boundary
        suffix = path.suffix.lower()
        if suffix == ".m4a":
            raise RuntimeError(
                "This M4A file could not be decoded in the current environment. M4A support depends on the "
                "system audio decoder, so if this happens, try exporting the same recording as WAV or MP3."
            ) from exc

        readable_suffix = suffix[1:].upper() if suffix else "audio"
        raise RuntimeError(
            f"This {readable_suffix} file could not be decoded cleanly. Try a short WAV file first, or re-export "
            "the same take and upload it again."
        ) from exc

    return signal, sample_rate


def detect_notes(
    audio_path: str | Path,
    expected_note_count: int | None = None,
) -> tuple[list[DetectedNote], dict[str, object]]:
    """Detect note-like segments from a monophonic performance.

    The function uses two pieces of information:
    - onset detection to guess note boundaries
    - pYIN pitch tracking to estimate the note inside each segment

    If onset detection is clearly too weak or too busy for the selected
    reference, the code falls back to evenly spaced segments over the active
    voiced span. That keeps simple scale checks usable without pretending to
    solve arbitrary transcription.
    """

    signal, sample_rate = load_audio(audio_path)
    audio_duration = librosa.get_duration(y=signal, sr=sample_rate)

    onset_times = librosa.onset.onset_detect(
        y=signal,
        sr=sample_rate,
        hop_length=DEFAULT_HOP_LENGTH,
        units="time",
        backtrack=False,
    )
    cleaned_onsets = _clean_onset_times(onset_times, audio_duration)

    f0, voiced_flag, voiced_prob = librosa.pyin(
        signal,
        sr=sample_rate,
        fmin=librosa.note_to_hz("C3"),
        fmax=librosa.note_to_hz("C6"),
        hop_length=DEFAULT_HOP_LENGTH,
    )
    frame_times = librosa.times_like(f0, sr=sample_rate, hop_length=DEFAULT_HOP_LENGTH)
    active_start_sec, active_end_sec = _active_voiced_span(frame_times, f0, voiced_flag, audio_duration)

    detected_notes = _segment_notes_from_boundaries(
        boundaries=cleaned_onsets,
        audio_duration=audio_duration,
        f0=f0,
        voiced_flag=voiced_flag,
        voiced_prob=voiced_prob,
        frame_times=frame_times,
    )
    initial_detected_note_count = len(detected_notes)

    used_uniform_fallback = False
    if expected_note_count and _should_use_uniform_fallback(initial_detected_note_count, expected_note_count):
        fallback_boundaries = _build_uniform_boundaries(active_start_sec, active_end_sec, expected_note_count)
        fallback_notes = _segment_notes_from_boundaries(
            boundaries=fallback_boundaries,
            audio_duration=active_end_sec,
            f0=f0,
            voiced_flag=voiced_flag,
            voiced_prob=voiced_prob,
            frame_times=frame_times,
        )
        if fallback_notes:
            detected_notes = fallback_notes
            used_uniform_fallback = True

    debug = {
        "audio_duration_sec": round(float(audio_duration), 3),
        "active_start_sec": round(float(active_start_sec), 3),
        "active_end_sec": round(float(active_end_sec), 3),
        "raw_onset_count": int(len(onset_times)),
        "cleaned_onset_count": int(len(cleaned_onsets)),
        "cleaned_onsets_sec": [round(float(onset), 3) for onset in cleaned_onsets],
        "initial_detected_note_count": int(initial_detected_note_count),
        "detected_note_count": int(len(detected_notes)),
        "used_uniform_fallback": used_uniform_fallback,
    }
    return detected_notes, debug


def _active_voiced_span(
    frame_times: np.ndarray,
    f0: np.ndarray,
    voiced_flag: np.ndarray,
    audio_duration: float,
) -> tuple[float, float]:
    """Estimate the part of the file that actually contains a pitched line."""
    valid_voice_mask = np.isfinite(f0) & voiced_flag
    if not np.any(valid_voice_mask):
        return 0.0, audio_duration

    voiced_times = frame_times[valid_voice_mask]
    hop_duration = DEFAULT_HOP_LENGTH / DEFAULT_SAMPLE_RATE
    start_sec = max(0.0, float(voiced_times[0]) - hop_duration)
    end_sec = min(audio_duration, float(voiced_times[-1]) + hop_duration)

    if end_sec - start_sec < MIN_SEGMENT_DURATION_SEC:
        return 0.0, audio_duration

    return start_sec, end_sec


def _should_use_uniform_fallback(detected_note_count: int, expected_note_count: int) -> bool:
    """Decide when the reference count should guide segmentation."""
    if detected_note_count < max(1, expected_note_count // 2):
        return True
    return detected_note_count > expected_note_count * MAX_SEGMENTS_PER_EXPECTED_NOTE


def _clean_onset_times(onset_times: np.ndarray, audio_duration: float) -> list[float]:
    """Sort, deduplicate, and lightly smooth the onset list."""
    if onset_times.size == 0:
        return [0.0]

    sorted_onsets = sorted(float(onset) for onset in onset_times if onset < audio_duration)
    cleaned: list[float] = []

    if sorted_onsets[0] > MIN_ONSET_GAP_SEC:
        cleaned.append(0.0)

    for onset in sorted_onsets:
        if not cleaned or onset - cleaned[-1] >= MIN_ONSET_GAP_SEC:
            cleaned.append(onset)

    return cleaned or [0.0]


def _build_uniform_boundaries(start_sec: float, end_sec: float, note_count: int) -> list[float]:
    """Fallback boundary builder used when onset detection is too weak or too busy."""
    if note_count <= 0:
        return [start_sec]

    usable_duration = max(MIN_SEGMENT_DURATION_SEC, end_sec - start_sec)
    step = usable_duration / note_count
    return [start_sec + index * step for index in range(note_count)]


def _segment_notes_from_boundaries(
    boundaries: list[float],
    audio_duration: float,
    f0: np.ndarray,
    voiced_flag: np.ndarray,
    voiced_prob: np.ndarray,
    frame_times: np.ndarray,
) -> list[DetectedNote]:
    """Turn boundaries plus a frame-level pitch track into note objects."""
    notes: list[DetectedNote] = []
    segment_starts = sorted(boundaries)
    segment_ends = segment_starts[1:] + [audio_duration]

    for start_sec, end_sec in zip(segment_starts, segment_ends):
        if end_sec - start_sec < MIN_SEGMENT_DURATION_SEC:
            continue

        in_segment = (frame_times >= start_sec) & (frame_times < end_sec)
        if not np.any(in_segment):
            continue

        segment_f0 = f0[in_segment]
        segment_flags = voiced_flag[in_segment]
        segment_probs = voiced_prob[in_segment]
        valid_pitch_mask = np.isfinite(segment_f0) & segment_flags

        if not np.any(valid_pitch_mask):
            continue

        valid_f0 = segment_f0[valid_pitch_mask]
        valid_probs = segment_probs[valid_pitch_mask]
        midi_values = librosa.hz_to_midi(valid_f0)
        median_midi = float(np.median(midi_values))
        rounded_note = librosa.midi_to_note(int(round(median_midi)))

        notes.append(
            DetectedNote(
                onset_sec=float(start_sec),
                end_sec=float(end_sec),
                midi=median_midi,
                note_name=rounded_note,
                confidence=float(np.median(valid_probs)),
                voiced_fraction=float(np.mean(valid_pitch_mask)),
            )
        )

    return notes
