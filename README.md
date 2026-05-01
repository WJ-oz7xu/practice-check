# Practice Check

Practice Check is a Streamlit MVP that helps a serious music student turn a messy practice moment into one clear next step between lessons.

The promise is intentionally truthful: Practice Check narrows practice focus. It does not perfectly diagnose every recording, replace a teacher, or score arbitrary repertoire.

## Best Demo Path

1. Open the app.
2. Start on `Practice Note Builder`.
3. Choose a practice area, what felt difficult, and available time.
4. Click **Build my practice note**.
5. Show the generated `Practice focus`, `Why this matters`, `Try this next`, and `Short repetition plan`.
6. Click **Download practice note** to save the result as markdown.
7. Optional: open `Guided Check`, choose a reference, and click **Review sample take** to demonstrate audio-assisted feedback.

This is the safest challenge demo because it works without requiring a clean recording, codec support, or pitch tracking success.

## What The App Currently Does

- Provides a reliable no-recording `Practice Note Builder`.
- Generates one focused practice note from practice area, difficulty, time available, and optional student notes.
- Lets the student download the practice note as a markdown file.
- Includes a tiny local/session feedback control: `Useful`, `Somewhat`, or `Not yet`.
- Supports audio-assisted `Guided Check` for fourteen selected C major and A minor references.
- Accepts short monophonic `WAV`, `MP3`, and `M4A` recordings.
- Allows reasonable octave differences in Guided Check for matching scale patterns.
- Warns instead of guessing when guided audio does not match the selected reference closely enough.
- Offers `Freeform Sketch` as a clearly experimental broad-cue mode, not a scoring mode.

## Current Guided References

- `C Major Five-Note Ascending`: `C4 D4 E4 F4 G4`
- `C Major Five-Note Descending`: `G4 F4 E4 D4 C4`
- `C Major One-Octave Ascending`: `C4 D4 E4 F4 G4 A4 B4 C5`
- `C Major One-Octave Descending`: `C5 B4 A4 G4 F4 E4 D4 C4`
- `C Major One-Octave Up and Down`: `C4 D4 E4 F4 G4 A4 B4 C5 B4 A4 G4 F4 E4 D4 C4`
- `A Minor Natural One-Octave Ascending`: `A3 B3 C4 D4 E4 F4 G4 A4`
- `A Minor Natural One-Octave Descending`: `A4 G4 F4 E4 D4 C4 B3 A3`
- `A Minor Natural One-Octave Up and Down`: `A3 B3 C4 D4 E4 F4 G4 A4 G4 F4 E4 D4 C4 B3 A3`
- `A Minor Harmonic One-Octave Ascending`: `A3 B3 C4 D4 E4 F4 G#4 A4`
- `A Minor Harmonic One-Octave Descending`: `A4 G#4 F4 E4 D4 C4 B3 A3`
- `A Minor Harmonic One-Octave Up and Down`: `A3 B3 C4 D4 E4 F4 G#4 A4 G#4 F4 E4 D4 C4 B3 A3`
- `A Minor Melodic One-Octave Ascending`: `A3 B3 C4 D4 E4 F#4 G#4 A4`
- `A Minor Melodic One-Octave Descending`: `A4 G4 F4 E4 D4 C4 B3 A3`
- `A Minor Melodic One-Octave Up and Down`: `A3 B3 C4 D4 E4 F#4 G#4 A4 G4 F4 E4 D4 C4 B3 A3`

## What To Test

1. `Practice Note Builder`: generate and download a note for at least two difficulties.
2. Feedback control: click `Useful`, `Somewhat`, or `Not yet` and confirm the local session response appears.
3. `Guided Check`: run the built-in sample for a C major or A minor reference.
4. Mismatch handling: choose a longer reference and upload or test a shorter take to confirm the app avoids overconfident feedback.
5. `Freeform Sketch`: upload a short monophonic line and confirm it is presented as broad guidance only.

## Reliability Boundaries

The app is most trustworthy when:

- Practice Note Builder is used for a quick self-check without audio.
- Guided Check uses one clean melodic line that matches the selected reference.
- The recording has little background noise.
- Notes have clear beginnings and are not buried in reverb or accompaniment.
- WAV is used when possible. MP3 and M4A are supported, but decoding and compression can affect results.

Known boundaries:

- No arbitrary repertoire scoring.
- No accompaniment or polyphonic piano analysis.
- No advanced technique diagnosis.
- No guarantee that M4A decoding behaves identically in every deployment environment.
- Freeform Sketch does not know the intended notes, score, or phrasing intention.

## How Codex Was Used

Codex helped design and implement the MVP iteratively: initial Streamlit structure, guided exercise references, audio onset/pitch comparison, octave-flexible matching, mismatch warnings, the reliability-first Practice Note Builder, UI copy refinements, tests, and deployment hardening. The final product direction came from repeated testing with real recordings and choosing trustworthiness over overclaiming.

## Project Layout

```text
music_mvp_v0/
  .streamlit/
    config.toml
  app.py
  run_analysis.py
  requirements.txt
  runtime.txt
  packages.txt
  README.md
  data/exercises/
  samples/
  src/
    audio_analysis.py
    compare.py
    core.py
    demo_sample.py
    exercise_library.py
    feedback.py
    freeform.py
    models.py
    practice_note_builder.py
  tests/
    test_guided_matching.py
    test_practice_note_builder.py
```

## Run Locally

Use Python `3.11` if possible.

```bash
cd "/Users/williamjin/Projects/music_mvp_v0"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL shown in the terminal.

## Streamlit Cloud Notes

- `requirements.txt` pins the Python packages.
- `runtime.txt` requests Python 3.11.
- `packages.txt` requests `ffmpeg`, which improves MP3/M4A decoding reliability.
- If deployment audio decoding is inconsistent, demo Practice Note Builder first and use WAV for Guided Check.

## Streamlit Cloud Deployment Steps

This local folder is not currently a git repository, so Streamlit Cloud will need the project in a GitHub repository first.

1. Create a new GitHub repository for `music_mvp_v0`.
2. Upload or push the contents of `/Users/williamjin/Projects/music_mvp_v0`.
3. Confirm these files are at the repository root: `app.py`, `requirements.txt`, `runtime.txt`, `packages.txt`, and `.streamlit/config.toml`.
4. Go to Streamlit Community Cloud and choose **New app**.
5. Select the GitHub repository and branch.
6. Set the main file path to `app.py`.
7. Deploy the app.
8. After deployment, open the live URL and test `Practice Note Builder` first.
9. Optional audio test: run the built-in Guided Check sample before testing uploaded MP3/M4A files.

## Submission Screenshot Recommendation

Use a wide browser screenshot after generating a Practice Note. The strongest preview area is the top hero plus the first tab showing `Your Focused Practice Note`, the four result cards, and the `Download practice note` button. This shows the product promise and the reliable core loop without depending on audio upload behavior.

## Optional Terminal Test

```bash
python run_analysis.py "/absolute/path/to/your_take.wav"
python run_analysis.py "/absolute/path/to/your_scale.m4a" --exercise a_minor_harmonic_up_down
```

## Internal Checks

Run:

```bash
env PYTHONPYCACHEPREFIX=/tmp/codex-pycache .venv/bin/python -m compileall app.py run_analysis.py src tests
.venv/bin/python -m unittest discover tests
```

The tests cover:

- expected-octave guided matching
- one-octave-lower guided matching
- mismatch warning for short take vs longer reference
- all guided sample references
- Practice Note Builder output completeness
- Practice Note Builder fallback defaults
- markdown download formatting

## Challenge Submission Assets

### Project Title Options

1. Practice Check: Focused Practice Between Lessons
2. Practice Check: One Clear Next Step
3. Between Lessons: A Practice Focus Builder

### 500-Character Project Description

Practice Check helps serious music students turn a messy practice moment into one clear next step between lessons. I built it from my own experience practicing without immediate feedback. With Codex, I designed a Streamlit MVP, iterated audio-guided checks, added a reliable no-recording Practice Note Builder, and hardened the app around truthful limits and deployable UX.
