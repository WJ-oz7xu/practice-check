"""Student-facing Streamlit app for the Practice Check MVP.

Version 11 hardens the submission: Practice Note Builder is the reliable first
path, Guided Check remains audio-assisted, and Freeform Sketch stays secondary.
"""

from __future__ import annotations

import html
import tempfile
from pathlib import Path

import streamlit as st

from src.core import analyze_performance_file
from src.demo_sample import build_demo_sample_wav
from src.exercise_library import list_exercises, load_exercise
from src.freeform import analyze_freeform_file, note_path as freeform_note_path
from src.models import AnalysisResult, DetectedNote, Exercise, Issue
from src.practice_note_builder import (
    DIFFICULTY_OPTIONS,
    PRACTICE_AREAS,
    TIME_OPTIONS,
    build_practice_note,
    format_practice_note_markdown,
)

APP_TITLE = "Practice Check"
DEFAULT_EXERCISE_SLUG = "c_major_five_note"
SUPPORTED_UPLOAD_TYPES = ["wav", "mp3", "m4a"]
AUDIO_FORMAT_BY_SUFFIX = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
}


def inject_styles() -> None:
    """Add visual polish while staying inside Streamlit."""

    st.markdown(
        """
        <style>
        .stApp { background: linear-gradient(180deg, #f6fbf8 0%, #edf5f0 48%, #f8faf8 100%); }
        .block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 3.5rem; }
        h1, h2, h3 { color: #102f2a; letter-spacing: 0; }
        div[data-testid="stTabs"] button { font-size: 1rem; font-weight: 700; }
        div.stButton > button {
            border-radius: 8px;
            min-height: 3rem;
            font-weight: 800;
            border: 1px solid #0f766e;
            background: #0f766e;
            color: white;
        }
        div.stButton > button:hover { border-color: #0b5f59; background: #0b5f59; color: white; }
        .pc-hero {
            background: radial-gradient(circle at top left, rgba(243, 201, 105, 0.26), transparent 30%),
                        linear-gradient(135deg, #102f2a 0%, #173f37 60%, #495c35 100%);
            color: #f7fbf8;
            border-radius: 8px;
            padding: 2.5rem 2.2rem;
            border: 1px solid rgba(255, 255, 255, 0.18);
            box-shadow: 0 20px 60px rgba(16, 47, 42, 0.20);
            text-align: center;
        }
        .pc-eyebrow {
            color: #f3c969;
            font-size: 0.82rem;
            font-weight: 800;
            text-transform: uppercase;
        }
        .pc-hero h1 {
            color: #fffdf6;
            font-size: 3.28rem;
            line-height: 1.06;
            margin: 0.3rem auto 0.8rem auto;
            max-width: 830px;
        }
        .pc-lede {
            color: #e4eee9;
            font-size: 1.16rem;
            line-height: 1.62;
            max-width: 820px;
            margin: 0 auto;
        }
        .pc-hero-metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
            gap: 0.8rem;
            margin: 1.6rem auto 0 auto;
            max-width: 760px;
        }
        .pc-hero-metrics div {
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 8px;
            padding: 0.75rem 0.85rem;
        }
        .pc-hero-metrics strong { color: #fffdf6; font-size: 1.15rem; }
        .pc-hero-metrics span { color: #c8d9d3; font-size: 0.88rem; }
        .pc-supports {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 0.85rem;
            margin: 1.15rem 0 1.25rem 0;
        }
        .pc-supports div, .pc-card, .pc-result-panel {
            border: 1px solid #d7e3dd;
            border-radius: 8px;
            padding: 1rem 1.05rem;
            background: rgba(255, 255, 255, 0.84);
            color: #243a35;
            box-shadow: 0 10px 28px rgba(16, 47, 42, 0.07);
        }
        .pc-card h4, .pc-result-panel h4 { margin: 0 0 0.45rem 0; color: #102f2a; font-size: 1.02rem; }
        .pc-card p, .pc-result-panel p { margin: 0; color: #53645f; line-height: 1.55; }
        .pc-founder {
            background: #fffaf0;
            border: 1px solid #ecd9a8;
            border-radius: 8px;
            padding: 1rem 1.1rem;
            color: #3b3424;
            margin: 1rem 0 1.1rem 0;
            font-size: 1.02rem;
            line-height: 1.55;
        }
        .pc-small-label {
            color: #687770;
            font-size: 0.78rem;
            font-weight: 800;
            text-transform: uppercase;
        }
        .pc-result-note {
            border-left: 5px solid #0f766e;
            background: linear-gradient(135deg, #f4fbf7 0%, #fffdf7 100%);
            border-radius: 8px;
            padding: 1.05rem 1.1rem;
            margin: 0.4rem 0 1.1rem 0;
            box-shadow: 0 12px 32px rgba(16, 47, 42, 0.08);
        }
        .pc-result-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 0.9rem;
            margin: 0.8rem 0 1.1rem 0;
        }
        .pc-result-panel strong { color: #102f2a; }
        .pc-mode-note {
            border: 1px solid #d7e3dd;
            border-radius: 8px;
            padding: 1rem 1.1rem;
            background: #fffdf7;
            color: #31433f;
            margin: 0.8rem 0 1.1rem 0;
            line-height: 1.55;
        }
        .pc-fallback {
            border-left: 5px solid #f3c969;
            background: linear-gradient(135deg, #fff9ea 0%, #f7fbf8 100%);
            margin: 0.4rem 0 1.1rem 0;
        }
        .pc-builder-meta {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 0.7rem;
            margin-top: 0.85rem;
        }
        .pc-builder-meta div {
            border: 1px solid #d7e3dd;
            border-radius: 8px;
            padding: 0.75rem;
            background: rgba(255, 255, 255, 0.7);
        }
        .pc-muted { color: #65736f; }
        @media (max-width: 640px) {
            .pc-hero { padding: 1.35rem; }
            .pc-hero h1 { font-size: 2.25rem; }
            .pc-lede { font-size: 1rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def get_supported_exercises() -> list[dict[str, str | int]]:
    """Return lightweight exercise metadata for Streamlit widgets."""

    options: list[dict[str, str | int]] = []
    for exercise in list_exercises():
        options.append(
            {
                "slug": exercise.slug,
                "title": exercise.title,
                "family": _exercise_family(exercise),
                "exercise_type": _exercise_type(exercise),
                "description": exercise.description,
                "note_count": len(exercise.notes),
                "note_path": " - ".join(note.note_name for note in exercise.notes),
                "selector_label": _selector_label(exercise),
            }
        )
    return options


@st.cache_data(show_spinner=False)
def get_demo_sample(exercise_slug: str) -> tuple[bytes, str]:
    """Build one deterministic demo recording for the selected exercise."""

    exercise = load_exercise(exercise_slug)
    return build_demo_sample_wav(exercise)


def _exercise_family(exercise: Exercise) -> str:
    """Group exercises by musical family for the selector."""

    if exercise.title.startswith("A Minor"):
        return "A minor"
    return "C major"


def _exercise_type(exercise: Exercise) -> str:
    """Group exercises by practical shape inside each family."""

    if "Five-Note" in exercise.title:
        return "Five-note patterns"
    if "Up and Down" in exercise.title:
        return "One-octave up and down"
    return "One-octave scales"


def _selector_label(exercise: Exercise) -> str:
    """Show the exercise shape and length without making the dropdown noisy."""

    short_title = exercise.title.replace("C Major ", "").replace("A Minor ", "")
    short_title = short_title.replace("One-Octave ", "")
    return f"{short_title} ({len(exercise.notes)} notes)"


def audio_format_for_suffix(file_suffix: str) -> str:
    """Return the browser audio MIME type for a known upload suffix."""

    return AUDIO_FORMAT_BY_SUFFIX.get(file_suffix.lower(), "audio/wav")


def _write_temp_audio(audio_bytes: bytes, file_suffix: str) -> Path:
    """Write uploaded audio to a temporary file with a decoder-friendly suffix."""

    safe_suffix = file_suffix.lower() if file_suffix.lower() in AUDIO_FORMAT_BY_SUFFIX else ".wav"
    with tempfile.NamedTemporaryFile(delete=False, suffix=safe_suffix) as temp_file:
        temp_file.write(audio_bytes)
        return Path(temp_file.name)


def analyze_audio_bytes(
    audio_bytes: bytes,
    source_label: str,
    exercise_slug: str,
    file_suffix: str = ".wav",
) -> dict[str, object]:
    """Write audio bytes to a temporary file and run the guided analysis."""

    temp_path = _write_temp_audio(audio_bytes, file_suffix)
    try:
        result = analyze_performance_file(temp_path, exercise_slug=exercise_slug)
        return {
            "source_label": source_label,
            "exercise_slug": exercise_slug,
            "result": result,
        }
    finally:
        temp_path.unlink(missing_ok=True)


def analyze_freeform_audio_bytes(audio_bytes: bytes, source_label: str, file_suffix: str = ".wav") -> dict[str, object]:
    """Write audio bytes to a temporary file and run broad freeform guidance."""

    temp_path = _write_temp_audio(audio_bytes, file_suffix)
    try:
        result = analyze_freeform_file(temp_path)
        return {
            "source_label": source_label,
            "result": result,
        }
    finally:
        temp_path.unlink(missing_ok=True)


def store_analysis_result(audio_bytes: bytes, source_label: str, exercise_slug: str, file_suffix: str) -> None:
    """Run one guided analysis request and store either a result or a friendly error."""

    try:
        st.session_state.analysis_payload = analyze_audio_bytes(audio_bytes, source_label, exercise_slug, file_suffix)
        st.session_state.analysis_error = None
    except Exception as exc:  # noqa: BLE001 - user-facing app boundary
        st.session_state.analysis_payload = None
        st.session_state.analysis_error = str(exc)


def store_freeform_result(audio_bytes: bytes, source_label: str, file_suffix: str) -> None:
    """Run one exploratory analysis request and store either a result or an error."""

    try:
        st.session_state.freeform_payload = analyze_freeform_audio_bytes(audio_bytes, source_label, file_suffix)
        st.session_state.freeform_error = None
    except Exception as exc:  # noqa: BLE001 - user-facing app boundary
        st.session_state.freeform_payload = None
        st.session_state.freeform_error = str(exc)


def clear_analysis_state() -> None:
    """Clear stale guided results when the selected reference changes."""

    st.session_state.analysis_payload = None
    st.session_state.analysis_error = None


def issue_support_text(issue: Issue) -> str:
    """Translate the chosen issue into quick musical language."""

    if issue.kind == "pitch" and issue.expected_note_name and issue.detected_note_name:
        return (
            f"That spot in the pattern needs to settle more clearly. The app heard it closest to "
            f"{issue.detected_note_name}, after allowing for a reasonable octave shift."
        )

    if issue.kind == "timing":
        return "The pulse stayed less steady at that moment, so the shape of the line felt less settled."

    if issue.kind == "note_count_mismatch":
        return (
            "The app did not hear the expected number of clearly separated notes, so the melodic "
            "shape was harder to follow."
        )

    if issue.kind == "reference_mismatch":
        return (
            "The recording seems to have a different length or note path than the selected reference, "
            "so a specific correction would be guesswork."
        )

    if issue.kind == "no_notes_detected":
        return "This recording did not give the app a clean single-line melody to follow."

    return "Nothing stood out strongly enough to interrupt the shape of the exercise."


def why_it_matters_text(issue: Issue) -> str:
    """Explain why the selected issue matters musically."""

    if issue.kind == "pitch":
        return (
            "When one note settles low or high, the ear stops hearing the exercise as one clean, "
            "connected gesture. Fixing that note helps the whole line sound more intentional."
        )

    if issue.kind == "timing":
        return (
            "In a stepwise exercise, steady timing helps the listener hear direction and control. "
            "If one note drifts, the phrase can feel hesitant instead of grounded."
        )

    if issue.kind == "note_count_mismatch":
        return (
            "Clear note beginnings matter because they tell the listener where each pitch belongs. "
            "Without them, accuracy is harder to judge and harder to improve."
        )

    if issue.kind == "reference_mismatch":
        return (
            "Good feedback depends on comparing your take with the right musical target. When the reference "
            "does not match the recording, the most helpful response is to reset the match before correcting details."
        )

    if issue.kind == "no_notes_detected":
        return (
            "The app can only help if the recorded line is clean enough to trace. A simpler, clearer "
            "take gives more trustworthy feedback."
        )

    return (
        "A stable take lets you spend the next repetition reinforcing what worked, instead of "
        "searching for problems that may not be there."
    )


def listening_summary(result: AnalysisResult) -> str:
    """Return one short summary of what the app heard."""

    if not result.detected_notes:
        return "The app could not trace a stable note sequence in this recording."

    expected_notes = " - ".join(note.note_name for note in result.exercise.notes)
    heard_notes = " - ".join(note.note_name for note in result.detected_notes)
    octave_shift = int(result.debug.get("octave_shift_semitones", 0) or 0)
    octave_note = ""
    if octave_shift:
        direction = "higher" if octave_shift > 0 else "lower"
        octave_count = abs(octave_shift) // 12
        plural = "s" if octave_count != 1 else ""
        octave_note = f" The app treated the take as the same pattern {octave_count} octave{plural} {direction}."
    return f"Reference shape: {expected_notes}. Heard path: {heard_notes}.{octave_note}"


def render_hero() -> None:
    """Show a polished product framing before the interactive flow."""

    st.markdown(
        """
        <section class="pc-hero">
            <div class="pc-eyebrow">Focused practice between lessons</div>
            <h1>Turn a messy practice moment into one clear next step.</h1>
            <p class="pc-lede">
                Practice Check helps a serious student narrow attention before the next repetition.
                Use guided audio when the recording is clean, or build a reliable practice note from
                what you noticed yourself. The goal is not perfect diagnosis; it is better, more focused
                practice between lessons.
            </p>
            <div class="pc-hero-metrics">
                <div><strong>14</strong><br><span>guided C major and A minor references</span></div>
                <div><strong>No recording required</strong><br><span>Practice Note Builder for messy practice days</span></div>
                <div><strong>3</strong><br><span>upload formats: WAV, MP3, M4A</span></div>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_supports_section() -> None:
    """Frame the current prototype honestly and compactly."""

    st.markdown(
        """
        <div class="pc-supports">
            <div><span class="pc-small-label">Start here</span><br>Practice Note Builder needs no clean recording</div>
            <div><span class="pc-small-label">Guided Check</span><br>Audio-assisted checks for selected references</div>
            <div><span class="pc-small-label">Experimental</span><br>Freeform Sketch gives broad cues only</div>
            <div><span class="pc-small-label">Current limit</span><br>No arbitrary repertoire scoring or polyphonic piano yet</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_exercise_selector() -> str:
    """Let the student choose the reference before uploading a take."""

    exercise_options = get_supported_exercises()
    families = ["C major", "A minor"]
    option_by_slug = {str(option["slug"]): option for option in exercise_options}

    st.subheader("Choose The Reference")
    st.write(
        "Pick the exact exercise you recorded first. That keeps the feedback useful instead of treating "
        "a different pattern as a mistake."
    )

    selected_family = st.radio(
        "Exercise family",
        options=families,
        horizontal=True,
        key="selected_exercise_family",
        on_change=clear_analysis_state,
    )
    family_options = [option for option in exercise_options if option["family"] == selected_family]
    family_slugs = [str(option["slug"]) for option in family_options]

    default_index = 0
    if DEFAULT_EXERCISE_SLUG in family_slugs:
        default_index = family_slugs.index(DEFAULT_EXERCISE_SLUG)

    selected_slug = st.selectbox(
        "Reference exercise",
        options=family_slugs,
        index=default_index,
        format_func=lambda slug: str(option_by_slug[slug]["selector_label"]),
        key=f"selected_exercise_slug_{selected_family.replace(' ', '_')}",
        on_change=clear_analysis_state,
    )

    selected = option_by_slug[selected_slug]
    st.markdown(
        f"""
        <div class="pc-mode-note">
            <span class="pc-small-label">Exercise type</span><br>{selected['exercise_type']}<br>
            <span class="pc-small-label">Reference notes</span><br>{selected['note_path']}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(selected["description"])
    return selected_slug


def render_guided_section() -> None:
    """Render the trustworthy reference-based practice flow."""

    st.markdown(
        """
        <div class="pc-mode-note">
            <span class="pc-small-label">Audio-guided mode</span><br>
            Use Guided Check when you recorded one of the references below. If the take is clean enough,
            the app compares the note path with the selected exercise and chooses one practice focus.
            If the audio is unclear, Practice Note Builder still gives you a useful next repetition.
        </div>
        """,
        unsafe_allow_html=True,
    )
    selected_exercise_slug = render_exercise_selector()
    st.divider()
    render_input_section(selected_exercise_slug)

    analysis_payload = st.session_state.get("analysis_payload")
    if analysis_payload and analysis_payload.get("exercise_slug") == selected_exercise_slug:
        st.divider()
        render_results(
            analysis_payload["result"],
            analysis_payload["source_label"],
        )


def render_recording_tips() -> None:
    """Show practical tips near the upload path without crowding the main flow."""

    st.markdown(
        """
        <div class="pc-mode-note">
            <span class="pc-small-label">Best results</span><br>
            Record one clean melodic line, use the selected reference exercise, leave a little silence before and after,
            avoid background noise, and use WAV when possible. MP3 and M4A are supported for convenience.
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_input_section(exercise_slug: str) -> None:
    """Show the sample path and the upload path in a consistent flow."""

    exercise = load_exercise(exercise_slug)
    demo_audio, demo_note = get_demo_sample(exercise_slug)

    st.subheader("Try It")
    sample_tab, upload_tab = st.tabs(["Try the sample take", "Upload your own take"])

    with sample_tab:
        st.caption(f"Use this generated {exercise.title} take first if you want to hear the feedback style.")
        st.audio(demo_audio, format="audio/wav")
        st.write(demo_note)
        if st.button("Review sample take", use_container_width=True, key=f"guided_sample_{exercise_slug}"):
            with st.spinner("Listening for one useful next correction..."):
                store_analysis_result(demo_audio, "Sample take", exercise_slug, ".wav")

    with upload_tab:
        st.caption(
            f"Upload a short recording of {exercise.title}. WAV is safest, and MP3/M4A are supported for easier testing."
        )
        render_recording_tips()
        uploaded_file = st.file_uploader(
            "Upload a WAV, MP3, or M4A file",
            type=SUPPORTED_UPLOAD_TYPES,
            label_visibility="collapsed",
            key="guided_upload",
            help=(
                "This version is most reliable with one clean melodic line that matches the selected reference. "
                "If an MP3 or M4A behaves strangely, try the same take as WAV."
            ),
        )

        if uploaded_file is not None:
            uploaded_bytes = uploaded_file.getvalue()
            file_suffix = Path(uploaded_file.name).suffix.lower()
            st.audio(uploaded_bytes, format=audio_format_for_suffix(file_suffix))
            if st.button("Review my take", use_container_width=True, key=f"guided_review_{exercise_slug}"):
                with st.spinner("Listening for one useful next correction..."):
                    store_analysis_result(uploaded_bytes, uploaded_file.name, exercise_slug, file_suffix)
        else:
            note_path = " - ".join(note.note_name for note in exercise.notes)
            st.info(f"Upload a short WAV, MP3, or M4A of `{note_path}` when you are ready.")

    analysis_error = st.session_state.get("analysis_error")
    if analysis_error:
        st.error(analysis_error)


def render_practice_note_builder_section() -> None:
    """Render the reliable no-audio planning mode."""

    st.markdown(
        """
        <div class="pc-mode-note">
            <span class="pc-small-label">No recording required</span><br>
            Start here when you want the most reliable path. Practice Note Builder does not analyze sound;
            it turns your own observation into one focused practice plan for the next few repetitions.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Build A Practice Note")
    st.write(
        "Choose what you were working on, name what felt difficult, and get one concrete next step. "
        "This is the fastest demo path and the dependable fallback for real practice days."
    )

    area_col, detail_col = st.columns(2)
    with area_col:
        practice_area = st.selectbox(
            "Exercise family or practice area",
            options=PRACTICE_AREAS,
            key="builder_practice_area",
        )
        difficulty = st.selectbox(
            "What felt difficult?",
            options=DIFFICULTY_OPTIONS,
            key="builder_difficulty",
        )

    with detail_col:
        practice_time = st.radio(
            "Available practice time",
            options=TIME_OPTIONS,
            horizontal=True,
            key="builder_practice_time",
        )
        student_notes = st.text_area(
            "Optional notes from your practice session",
            placeholder="Example: The top turn felt rushed, and my wrist tightened near the return.",
            height=110,
            key="builder_student_notes",
        )

    if st.button("Build my practice note", use_container_width=True, key="builder_create_note"):
        st.session_state.practice_note_payload = build_practice_note(
            practice_area=practice_area,
            difficulty=difficulty,
            practice_time=practice_time,
            student_notes=student_notes,
        )

    practice_note_payload = st.session_state.get("practice_note_payload")
    if practice_note_payload:
        st.divider()
        render_practice_note_builder_result(practice_note_payload)


def render_practice_note_builder_result(note: dict[str, str]) -> None:
    """Present a manually generated practice note like a real product output."""

    st.subheader("Your Focused Practice Note")
    st.markdown(
        f"""
        <div class="pc-result-note">
            <span class="pc-small-label">Practice area</span><br>{html.escape(note['practice_area'])}<br>
            <div class="pc-builder-meta">
                <div><span class="pc-small-label">What felt difficult</span><br>{html.escape(note['difficulty'])}</div>
                <div><span class="pc-small-label">Available time</span><br>{html.escape(note['practice_time'])}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="pc-result-grid">
            <div class="pc-result-panel">
                <h4>Practice focus</h4>
                <p>{html.escape(note['practice_focus'])}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Why this matters</h4>
                <p>{html.escape(note['why_this_matters'])}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Try this next</h4>
                <p>{html.escape(note['try_this_next'])}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Short repetition plan</h4>
                <p>{html.escape(note['short_repetition_plan'])}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if note.get("student_notes"):
        st.caption(f"Your note to remember: {note['student_notes']}")

    st.download_button(
        "Download practice note",
        data=format_practice_note_markdown(note),
        file_name="practice-check-note.md",
        mime="text/markdown",
        use_container_width=True,
        key="builder_download_note",
    )
    render_builder_feedback()

    st.caption(
        "This plan is based on your self-check, not an automated diagnosis. Use it for the next few "
        "repetitions, then reassess."
    )



def render_builder_feedback() -> None:
    """Collect tiny local feedback without persistence or backend complexity."""

    st.markdown("#### Was this useful?")
    st.caption("This only stays in the current Streamlit session; it is a lightweight demo feedback control.")
    feedback_options = ["Useful", "Somewhat", "Not yet"]
    feedback_columns = st.columns(len(feedback_options))
    for index, option in enumerate(feedback_options):
        if feedback_columns[index].button(option, use_container_width=True, key=f"builder_feedback_{option}"):
            st.session_state.builder_feedback = option

    selected_feedback = st.session_state.get("builder_feedback")
    if selected_feedback:
        st.caption(f"Session feedback recorded: {selected_feedback}")



def render_freeform_section() -> None:
    """Render broad guidance for short melodies without a selected reference."""

    st.markdown(
        """
        <div class="pc-mode-note">
            <span class="pc-small-label">Experimental, secondary mode</span><br>
            Freeform Sketch gives broad listening cues for short monophonic lines. It is not a scoring tool,
            does not know the intended notes, and should not be treated as a diagnosis of technique or phrasing.
        </div>
        """,
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Upload a short melodic line for a broad cue",
        type=SUPPORTED_UPLOAD_TYPES,
        key="freeform_upload",
        help="Best with one clean voice or instrument line, ideally 3 to 20 seconds.",
    )

    if uploaded_file is not None:
        uploaded_bytes = uploaded_file.getvalue()
        file_suffix = Path(uploaded_file.name).suffix.lower()
        st.audio(uploaded_bytes, format=audio_format_for_suffix(file_suffix))
        if st.button("Sketch a practice focus", use_container_width=True, key="freeform_review"):
            with st.spinner("Listening for a broad practice focus..."):
                store_freeform_result(uploaded_bytes, uploaded_file.name, file_suffix)
    else:
        st.info("Upload a short monophonic melody only if you want a broad experimental cue, not accuracy scoring.")

    freeform_error = st.session_state.get("freeform_error")
    if freeform_error:
        st.error(freeform_error)

    freeform_payload = st.session_state.get("freeform_payload")
    if freeform_payload:
        st.divider()
        render_freeform_results(freeform_payload)


def render_freeform_results(payload: dict[str, object]) -> None:
    """Present broad, non-score-based freeform guidance."""

    result = payload["result"]
    source_label = html.escape(str(payload["source_label"]))
    focus = result["focus"]
    detected_notes: list[DetectedNote] = result["detected_notes"]

    st.subheader("Experimental Broad Cue")
    st.markdown(
        f"""
        <div class="pc-result-note">
            <span class="pc-small-label">Reviewed take</span><br>{source_label}<br>
            <span class="pc-small-label">Mode</span><br>Freeform Sketch: broad cue only, not correctness scoring
        </div>
        """,
        unsafe_allow_html=True,
    )

    focus_title = str(focus["title"])
    focus_message = str(focus["message"])
    if focus["tone"] == "good":
        st.success(focus_title)
    elif focus["tone"] == "reset":
        st.error(focus_title)
    else:
        st.warning(focus_title)

    st.markdown(
        f"""
        <div class="pc-result-grid">
            <div class="pc-result-panel">
                <h4>Practice focus</h4>
                <p>{html.escape(focus_message)}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Why this may help</h4>
                <p>{html.escape(str(focus['why']))}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Try this next</h4>
                <p>{html.escape(str(focus['next_step']))}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("What the app could trace (optional)", expanded=False):
        st.caption(freeform_note_path(detected_notes))

    with st.expander("Optional deeper details", expanded=False):
        if detected_notes:
            st.table(
                [
                    {
                        "note": note.note_name,
                        "onset_sec": round(note.onset_sec, 2),
                        "end_sec": round(note.end_sec, 2),
                        "confidence": round(note.confidence, 2),
                    }
                    for note in detected_notes
                ]
            )
        else:
            st.write("No stable note path was detected in this take.")


def should_offer_builder_fallback(issue: Issue) -> bool:
    """Return True when audio feedback should recover into the no-audio path."""

    return issue.kind in {"no_notes_detected", "reference_mismatch", "note_count_mismatch"}


def render_builder_fallback_card() -> None:
    """Offer a constructive next step when audio analysis is not trustworthy."""

    st.markdown(
        """
        <div class="pc-result-panel pc-fallback">
            <span class="pc-small-label">Still useful</span>
            <h4>Use Practice Note Builder to still turn this practice moment into a plan</h4>
            <p>
                This take was not clear enough for confident audio-guided feedback. Go to the Practice Note
                Builder tab, choose what felt difficult, pick your available time, and get one focused next
                repetition instead of restarting from zero.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )



def render_results(result: AnalysisResult, source_label: str) -> None:
    """Present the guided analysis result in a teacher-like voice."""

    safe_source = html.escape(source_label)
    safe_reference = html.escape(result.exercise.title)

    st.subheader("Your Practice Note")
    st.markdown(
        f"""
        <div class="pc-result-note">
            <span class="pc-small-label">Reviewed take</span><br>{safe_source}<br>
            <span class="pc-small-label">Reference</span><br>{safe_reference}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if result.top_issue.kind == "no_obvious_issue":
        st.success(result.top_issue.message)
    elif result.top_issue.kind in {"no_notes_detected", "reference_mismatch"}:
        st.error(result.top_issue.message)
    else:
        st.warning(result.top_issue.message)

    st.markdown(
        f"""
        <div class="pc-result-grid">
            <div class="pc-result-panel">
                <h4>What needs attention</h4>
                <p>{html.escape(issue_support_text(result.top_issue))}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Why this may help</h4>
                <p>{html.escape(why_it_matters_text(result.top_issue))}</p>
            </div>
            <div class="pc-result-panel">
                <h4>Try this next</h4>
                <p>{html.escape(result.corrective_drill)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Use this as the next repetition to try. It is a practice focus, not a full diagnosis.")

    if should_offer_builder_fallback(result.top_issue):
        render_builder_fallback_card()

    st.markdown("#### Listening summary")
    st.caption(listening_summary(result))

    with st.expander("Optional deeper details", expanded=False):
        st.write(
            "The app listens for likely note beginnings and pitch centers, then compares that note path "
            "with the selected reference exercise."
        )
        st.write(
            "This works best with short, clean, monophonic recordings. It is meant to suggest a useful "
            "next step, not to replace a full lesson."
        )

        reference_col, detected_col = st.columns(2)

        with reference_col:
            st.markdown("**Reference exercise**")
            st.table(
                [
                    {
                        "note": note.note_name,
                        "start_sec": round(note.start_sec, 2),
                        "duration_sec": round(note.duration_sec, 2),
                    }
                    for note in result.exercise.notes
                ]
            )

        with detected_col:
            st.markdown("**Detected note path**")
            if result.detected_notes:
                st.table(
                    [
                        {
                            "note": note.note_name,
                            "onset_sec": round(note.onset_sec, 2),
                            "end_sec": round(note.end_sec, 2),
                            "confidence": round(note.confidence, 2),
                        }
                        for note in result.detected_notes
                    ]
                )
            else:
                st.write("No stable note path was detected in this take.")


def render_product_story() -> None:
    """Show truthful product framing without adding feature complexity."""

    st.subheader("Built For The Gap Between Lessons")
    st.write(
        "A teacher can shape interpretation, technique, and long-term growth. Practice Check is smaller: "
        "it helps a student decide what the next repetition should focus on when they are practicing alone, "
        "even when a recording is not clean enough for reliable analysis."
    )
    st.markdown(
        """
        <div class="pc-founder">
            Built from the experience of a serious music student who knows how hard it is to practice alone
            without immediate feedback.
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_one, col_two, col_three = st.columns(3)
    with col_one:
        st.markdown(
            """
            <div class="pc-card">
                <h4>Narrow attention</h4>
                <p>Instead of listing every possible flaw, the app surfaces one useful correction.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_two:
        st.markdown(
            """
            <div class="pc-card">
                <h4>Protect trust</h4>
                <p>If the take does not match the chosen reference, it says so instead of guessing.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_three:
        st.markdown(
            """
            <div class="pc-card">
                <h4>Make practice repeatable</h4>
                <p>The result becomes one next action: slow it down, isolate it, or record a cleaner take.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Current Prototype Supports")
    st.markdown(
        "- Guided audio checks for selected C major and A minor scale patterns.\n"
        "- Practice Note Builder for reliable planning without a recording.\n"
        "- Experimental freeform sketches for short monophonic melodies.\n"
        "- WAV, MP3, and M4A uploads.\n"
        "- One main focus and one next step per practice moment.\n"
        "- No arbitrary repertoire scoring, accompaniment analysis, or polyphonic piano feedback yet."
    )


def main() -> None:
    """Render the student-facing Streamlit app."""

    st.set_page_config(page_title=APP_TITLE, layout="centered")
    inject_styles()

    render_hero()
    render_supports_section()

    builder_tab, guided_tab, freeform_tab, story_tab = st.tabs(
        ["Practice Note Builder", "Guided Check", "Freeform Sketch", "Why It Helps"]
    )
    with builder_tab:
        render_practice_note_builder_section()
    with guided_tab:
        render_guided_section()
    with freeform_tab:
        render_freeform_section()
    with story_tab:
        render_product_story()


if __name__ == "__main__":
    main()
