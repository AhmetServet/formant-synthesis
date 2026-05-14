"""Streamlit web UI for Formant Synthesis.

Launch with: uv run formant serve
"""

import io
import json
import tempfile
from pathlib import Path

import numpy as np
import streamlit as st

from audio_utils import (
    normalize,
    spectrogram_to_bytes,
    write_wav,
)
from src.formant_synthesizer import FormantSynthesizer
from src.phonemes import (
    VOWELS,
    build_phoneme_params,
    generate_default_profile,
    load_voice_profile,
)
from src.sentence_builder import text_to_audio

# ── Page config ────────────────────────────────────────────────────
st.set_page_config(
    page_title="Formant Synthesis — Turkish",
    page_icon="🔊",
    layout="wide",
)

st.title("🔊 Formant Synthesis for Turkish")
st.caption("Klatt-style cascade/parallel formant synthesizer")

# ── Session state defaults ─────────────────────────────────────────
DEFAULTS = {
    "f0": 120.0,
    "speed": 1.0,
    "sample_rate": 22050,
    "open_quotient": 0.5,
    "flutter": 0.02,
    "transition_ms": 50.0,
    "profile": None,
    "current_audio": None,
    "current_sr": 22050,
    "show_spectrogram": False,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── Sidebar — global controls ──────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Global Settings")

    st.session_state["f0"] = st.slider(
        "F₀ (Pitch)", min_value=60, max_value=350,
        value=120, step=5,
        help="Fundamental frequency — perceived as voice pitch."
    )
    st.session_state["speed"] = st.slider(
        "Speed", min_value=0.5, max_value=2.5,
        value=1.0, step=0.1,
        help="Speaking rate. 1.0 = normal, 0.5 = half speed."
    )
    st.session_state["sample_rate"] = st.selectbox(
        "Sample Rate", [8000, 16000, 22050, 44100],
        index=2,
    )
    st.session_state["open_quotient"] = st.slider(
        "Open Quotient", min_value=0.3, max_value=0.7,
        value=0.5, step=0.05,
        help="Fraction of glottal cycle open. Higher = breathier."
    )
    st.session_state["flutter"] = st.slider(
        "Flutter", min_value=0.0, max_value=0.25,
        value=0.02, step=0.01,
        help="Random F₀ variation for naturalness."
    )
    st.session_state["transition_ms"] = st.slider(
        "Transition (ms)", min_value=10, max_value=150,
        value=30, step=10,
        help="Cross-fade duration between phonemes."
    )

    st.divider()
    st.session_state["show_spectrogram"] = st.checkbox(
        "Show Spectrogram", value=False,
    )

    # Voice profile upload
    st.divider()
    st.subheader("🎤 Voice Profile")
    uploaded_profile = st.file_uploader(
        "Load voice profile JSON",
        type=["json"],
        key="profile_uploader",
    )
    if uploaded_profile is not None:
        try:
            st.session_state["profile"] = json.loads(uploaded_profile.read())
            st.success(f"Loaded: {st.session_state['profile'].get('name', 'unknown')}")
        except Exception as e:
            st.error(f"Failed to load profile: {e}")
    elif st.button("Reset to defaults"):
        st.session_state["profile"] = None
        st.rerun()


def _render_vowel_space_plot():
    """Render a simple F1-F2 vowel space chart using st.scatter_chart."""
    import pandas as pd

    rows = []
    for char in VOWELS:
        # Read from current slider state if available, else from defaults
        vals = {}
        for k in ("f1", "f2", "f3", "f4", "b1", "b2", "b3", "b4"):
            sk = f"{k}_{char}"
            if sk in st.session_state:
                vals[k] = st.session_state[sk]
        if not vals:
            base = build_phoneme_params(char)
            pv = {}
            if st.session_state.get("profile") and "vowels" in st.session_state["profile"]:
                pv = st.session_state["profile"]["vowels"].get(char, {})
            for k in ("f1", "f2"):
                vals[k] = int(pv.get(k, base.get(k, 0)))
        rows.append({
            "vowel": char,
            "F1": vals.get("f1", 500),
            "F2": vals.get("f2", 1500),
        })

    df = pd.DataFrame(rows)
    df["F2_inv"] = -df["F2"]

    st.scatter_chart(
        df,
        x="F2_inv",
        y="F1",
        size=200,
        color=None,
        use_container_width=True,
    )
    st.caption("F₁ (vertical) correlates with vowel height. F₂ (horizontal, inverted) correlates with front/backness.")


# ── Tabs ────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs([
    "📝 Synthesize",
    "🎚️ Formant Controls",
    "📊 Voice Profile",
])


# ═══════════════════════════════════════════════════════════════════
# Tab 1: Synthesize
# ═══════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("Turkish Text to Speech")

    col1, col2 = st.columns([3, 1])
    with col1:
        text_input = st.text_input(
            "Enter Turkish text",
            value="Pijamalı hasta yağız şoföre çabucak güvendi",
            placeholder="Type Turkish text here...",
            key="text_input",
        )
    with col2:
        synthesize_btn = st.button(
            "🔊 Synthesize",
            type="primary",
            use_container_width=True,
        )

    if synthesize_btn and text_input.strip():
        with st.spinner("Synthesizing..."):
            synth = FormantSynthesizer(sample_rate=st.session_state["sample_rate"])

            overrides = {
                "open_quotient": st.session_state["open_quotient"],
            }
            profile_phonemes = None
            f0 = st.session_state["f0"]

            if st.session_state.get("profile"):
                profile = st.session_state["profile"]
                profile_phonemes = profile.get("vowels", None)
                if profile.get("f0_mean"):
                    f0 = profile["f0_mean"]

            _, audio = text_to_audio(
                text_input, synth,
                f0=f0,
                speed=st.session_state["speed"],
                transition_ms=st.session_state["transition_ms"],
                profile_phonemes=profile_phonemes,
                **overrides,
            )

            audio = normalize(audio)
            st.session_state["current_audio"] = audio
            st.session_state["current_sr"] = st.session_state["sample_rate"]

    # Display audio if available
    if st.session_state["current_audio"] is not None:
        st.divider()

        audio_data = st.session_state["current_audio"]
        sr = st.session_state["current_sr"]
        duration = len(audio_data) / sr

        col_a, col_b = st.columns([3, 1])
        with col_a:
            st.audio(audio_data, sample_rate=sr)
        with col_b:
            st.metric("Duration", f"{duration:.1f}s")
            st.metric("Samples", f"{len(audio_data):,}")

            # Download button
            wav_bytes = io.BytesIO()
            write_wav(wav_bytes, audio_data, sr)
            wav_bytes.seek(0)
            st.download_button(
                "💾 Download WAV",
                data=wav_bytes,
                file_name="obj/formant_output.wav",
                mime="audio/wav",
                use_container_width=True,
            )

        # Spectrogram
        if st.session_state["show_spectrogram"]:
            st.subheader("Spectrogram")
            png_bytes = spectrogram_to_bytes(
                audio_data, sr,
                title=f'"{text_input}"' if text_input else "Spectrogram",
            )
            st.image(png_bytes, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════
# Tab 2: Formant Controls
# ═══════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Per-Vowel Formant Controls")

    vowel_choice = st.selectbox(
        "Select vowel to edit",
        list(VOWELS.keys()),
        format_func=lambda c: f"{c}  ({VOWELS[c]['ipa']}) — {VOWELS[c]['height']} {VOWELS[c]['backness']} {'rounded' if VOWELS[c]['rounded'] else 'unrounded'}",
    )

    if vowel_choice:
        base = build_phoneme_params(vowel_choice)
        pv = {}
        if st.session_state.get("profile") and "vowels" in st.session_state["profile"]:
            pv = st.session_state["profile"]["vowels"].get(vowel_choice, {})

        def _default(k):
            return int(pv.get(k, base.get(k, 0)))

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Formant Frequencies (Hz)**")
            f1 = st.slider("F₁", 150, 1200, value=_default("f1"), key=f"f1_{vowel_choice}")
            f2 = st.slider("F₂", 500, 3000, value=_default("f2"), key=f"f2_{vowel_choice}")
            f3 = st.slider("F₃", 1500, 4500, value=_default("f3"), key=f"f3_{vowel_choice}")
            f4 = st.slider("F₄", 2500, 5500, value=_default("f4"), key=f"f4_{vowel_choice}")

        with col2:
            st.markdown("**Formant Bandwidths (Hz)**")
            b1 = st.slider("B₁", 20, 500, value=_default("b1"), key=f"b1_{vowel_choice}")
            b2 = st.slider("B₂", 20, 500, value=_default("b2"), key=f"b2_{vowel_choice}")
            b3 = st.slider("B₃", 50, 700, value=_default("b3"), key=f"b3_{vowel_choice}")
            b4 = st.slider("B₄", 50, 700, value=_default("b4"), key=f"b4_{vowel_choice}")

        st.divider()
        col_test, col_reset = st.columns(2)

        with col_test:
            if st.button("🔊 Test this vowel", use_container_width=True):
                synth = FormantSynthesizer(sample_rate=st.session_state["sample_rate"])
                params = build_phoneme_params(
                    vowel_choice,
                    f0=st.session_state["f0"],
                    open_quotient=st.session_state["open_quotient"],
                    f1=float(f1), f2=float(f2), f3=float(f3), f4=float(f4),
                    b1=float(b1), b2=float(b2), b3=float(b3), b4=float(b4),
                    duration_ms=500,
                )
                audio = synth.synthesize_phoneme(params, 0.5)
                audio = normalize(audio)
                st.session_state["current_audio"] = audio
                st.session_state["current_sr"] = st.session_state["sample_rate"]

        with col_reset:
            if st.button("↩ Reset this vowel", use_container_width=True):
                for k in ("f1", "f2", "f3", "f4", "b1", "b2", "b3", "b4"):
                    st.session_state.pop(f"{k}_{vowel_choice}", None)
                st.rerun()

        if st.session_state.get("current_audio") is not None:
            st.divider()
            st.markdown("**🔊 Preview**")
            st.audio(st.session_state["current_audio"],
                     sample_rate=st.session_state["current_sr"])

        # F1-F2 vowel space mini-plot
        st.markdown("---")
        st.markdown("**Vowel Space (F₁ vs F₂)**")
        _render_vowel_space_plot()


# ═══════════════════════════════════════════════════════════════════
# Tab 3: Voice Profile
# ═══════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Voice Profile Manager")

    st.markdown("""
    A **voice profile** captures the formant frequencies and pitch characteristics
    of a specific human voice. Loading a profile overrides the default formant values,
    making synthesized speech sound like that speaker.

    **To create a voice profile:**
    1. Record sustained vowels (a, e, ı, i, o, ö, u, ü) — 2–3 seconds each
    2. Use the CLI tool's `analyze` command (or an external tool like Praat) to extract formants
    3. Load the resulting JSON file in the Synthesize tab or upload it below
    """)

    st.divider()

    col_prof, col_gen = st.columns(2)

    with col_prof:
        st.markdown("**Upload a voice profile**")
        profile_upload = st.file_uploader(
            "Choose a JSON file",
            type=["json"],
            key="profile_upload_tab",
            label_visibility="collapsed",
        )
        if profile_upload is not None:
            try:
                profile_data = json.loads(profile_upload.read())
                st.session_state["profile"] = profile_data
                st.success(f"Profile '{profile_data.get('name', 'unknown')}' loaded and active!")

                # Show summary
                st.json({
                    "speaker": profile_data.get("speaker", "?"),
                    "f0_mean": profile_data.get("f0_mean", "?"),
                    "vowels": list(profile_data.get("vowels", {}).keys()),
                })
            except Exception as e:
                st.error(f"Invalid JSON: {e}")

    with col_gen:
        st.markdown("**Generate default profile**")
        if st.button("📄 Generate & Download", use_container_width=True):
            profile = generate_default_profile()
            profile_json = json.dumps(profile, indent=2, ensure_ascii=False)
            st.download_button(
                "💾 Download default_profile.json",
                data=profile_json,
                file_name="obj/default_profile.json",
                mime="application/json",
                use_container_width=True,
            )
            st.success("Default profile ready for download.")


if __name__ == "__main__":
    # Allow running directly: uv run streamlit run src/streamlit_app.py
    pass
