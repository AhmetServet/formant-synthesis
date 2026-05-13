"""CLI entry point for Formant Synthesis."""

import argparse
import os
import sys

from . import __version__
from .audio_utils import normalize, save_spectrogram, write_wav
from .formant_synthesizer import FormantSynthesizer
from .phonemes import (
    build_phoneme_params,
    generate_default_profile,
    list_phoneme_chars,
    save_voice_profile as save_profile,
)
from .sentence_builder import text_to_audio


def main():
    parser = argparse.ArgumentParser(
        prog="formant",
        description="Formant synthesis for Turkish language — Klatt-style synthesizer.",
    )
    parser.add_argument("--version", action="version", version=f"formant {__version__}")

    sub = parser.add_subparsers(dest="command", help="Available commands")

    # ── synthesize ─────────────────────────────────────────────────
    synth_parser = sub.add_parser("synthesize", help="Synthesize Turkish text to WAV")
    synth_parser.add_argument("text", help="Turkish text to synthesize")
    synth_parser.add_argument("-o", "--output", default="obj/output.wav", help="Output WAV file (default: obj/output.wav)")
    synth_parser.add_argument("--f0", "--pitch", type=float, default=120, help="Fundamental frequency in Hz (default: 120)")
    synth_parser.add_argument("--speed", type=float, default=1.0, help="Speaking rate multiplier (default: 1.0)")
    synth_parser.add_argument("--sample-rate", type=int, default=22050, help="Output sample rate in Hz (default: 22050)")
    synth_parser.add_argument("--transition-ms", type=float, default=35, help="Cross-fade duration between phonemes in ms (default: 35)")
    synth_parser.add_argument("--open-quotient", type=float, default=0.5, help="Glottal open quotient 0.3–0.7 (default: 0.5)")
    synth_parser.add_argument("--flutter", type=float, default=0.02, help="Random F0 variation 0–0.25 (default: 0.02)")
    synth_parser.add_argument("--spectrogram", action="store_true", help="Save a spectrogram image alongside the WAV")
    synth_parser.add_argument("--profile", help="Path to voice profile JSON (overrides default formant values)")
    synth_parser.add_argument("--normalize", action="store_true", default=True, help="Normalize output audio level")

    # ── test-vowels ────────────────────────────────────────────────
    test_parser = sub.add_parser("test-vowels", help="Synthesize all 8 Turkish vowels as a test")
    test_parser.add_argument("-o", "--output", default="obj/test_vowels.wav", help="Output WAV file")
    test_parser.add_argument("--f0", "--pitch", type=float, default=120, help="Fundamental frequency in Hz")
    test_parser.add_argument("--sample-rate", type=int, default=22050)
    test_parser.add_argument("--open-quotient", type=float, default=0.5)
    test_parser.add_argument("--profile", help="Voice profile JSON")
    test_parser.add_argument("--spectrogram", action="store_true")

    # ── phonemes ───────────────────────────────────────────────────
    phon_parser = sub.add_parser("phonemes", help="List available Turkish phonemes")

    # ── default-profile ────────────────────────────────────────────
    prof_parser = sub.add_parser("default-profile", help="Generate and save the default voice profile")
    prof_parser.add_argument("-o", "--output", default="obj/default_profile.json", help="Output JSON file")

    # ── serve ──────────────────────────────────────────────────────
    sub.add_parser("serve", help="Launch the Streamlit web interface")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "synthesize":
        _cmd_synthesize(args)
    elif args.command == "test-vowels":
        _cmd_test_vowels(args)
    elif args.command == "phonemes":
        _cmd_phonemes()
    elif args.command == "default-profile":
        _cmd_default_profile(args)
    elif args.command == "serve":
        _cmd_serve()
    else:
        parser.print_help()


# ═══════════════════════════════════════════════════════════════════
# Command implementations
# ═══════════════════════════════════════════════════════════════════

def _cmd_synthesize(args):
    """Synthesize Turkish text to WAV."""
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    synth = FormantSynthesizer(sample_rate=args.sample_rate)

    overrides = {
        "open_quotient": args.open_quotient,
    }

    # Load voice profile if provided
    if args.profile:
        from .phonemes import load_voice_profile, apply_voice_profile
        profile = load_voice_profile(args.profile)
        # We apply profile by passing overrides to text_to_audio
        # For now, load profile vowels as overrides
        if "vowels" in profile:
            overrides["profile_vowels"] = profile["vowels"]
        if "f0_mean" in profile:
            f0 = profile["f0_mean"]
        else:
            f0 = args.f0
        if "sample_rate" in profile:
            synth = FormantSynthesizer(sample_rate=profile.get("sample_rate", args.sample_rate) or args.sample_rate)
    else:
        f0 = args.f0

    print(f"Synthesizing: \"{args.text}\"")
    print(f"  F₀: {f0} Hz  |  Speed: {args.speed}x  |  SR: {args.sample_rate} Hz")
    print(f"  Output: {args.output}")

    _, audio = text_to_audio(
        args.text, synth,
        f0=f0, speed=args.speed,
        transition_ms=args.transition_ms,
        **overrides,
    )

    if args.normalize:
        audio = normalize(audio)

    write_wav(args.output, audio, args.sample_rate)
    duration = len(audio) / args.sample_rate
    print(f"  Done — {len(audio)} samples ({duration:.2f}s) written to {args.output}")

    if args.spectrogram:
        spec_path = args.output.rsplit(".", 1)[0] + "_spectrogram.png"
        save_spectrogram(audio, args.sample_rate, spec_path, title=f'"{args.text}"')
        print(f"  Spectrogram saved to {spec_path}")


def _cmd_test_vowels(args):
    """Synthesize all 8 Turkish vowels sequentially."""
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    synth = FormantSynthesizer(sample_rate=args.sample_rate)
    vowels = ["a", "e", "ı", "i", "o", "ö", "u", "ü"]

    # Load profile if provided
    if args.profile:
        from .phonemes import load_voice_profile
        profile = load_voice_profile(args.profile)
        profile_vowels = profile.get("vowels", {})
    else:
        profile_vowels = {}

    segments = []
    gap = {"type": "silence", "f0": 0, "av": 0, "af": 0, "ah": 0,
           "duration_ms": 150, "attack_ms": 10, "release_ms": 10}

    for v in vowels:
        params = build_phoneme_params(v, f0=args.f0, open_quotient=args.open_quotient)
        if v in profile_vowels:
            for key in ("f1", "f2", "f3", "f4", "b1", "b2", "b3", "b4"):
                if key in profile_vowels[v]:
                    params[key] = profile_vowels[v][key]
        params["duration_ms"] = 400  # longer for test tones
        segments.append(params)
        segments.append(dict(gap))  # silence between vowels

    print(f"Synthesizing 8 Turkish vowels at F₀={args.f0} Hz → {args.output}")
    audio = synth.synthesize_sequence(segments, transition_ms=30)
    audio = normalize(audio)
    write_wav(args.output, audio, args.sample_rate)
    duration = len(audio) / args.sample_rate
    print(f"  Done — {len(audio)} samples ({duration:.2f}s) written to {args.output}")

    if args.spectrogram:
        spec_path = args.output.rsplit(".", 1)[0] + "_spectrogram.png"
        save_spectrogram(audio, args.sample_rate, spec_path, title="Turkish Vowels")
        print(f"  Spectrogram saved to {spec_path}")


def _cmd_phonemes():
    """List all available Turkish phonemes."""
    from .phonemes import ALL_PHONEMES
    print("Turkish Phoneme Inventory\n")
    print(f"{'Char':<6} {'IPA':<6} {'Type':<14} {'F1':<6} {'F2':<6} {'F3':<6} {'F4':<6} {'Dur(ms)':<8}")
    print("-" * 65)
    for char in sorted(ALL_PHONEMES):
        p = ALL_PHONEMES[char]
        print(f"{p['char']:<6} {p['ipa']:<6} {p['type']:<14} "
              f"{p.get('f1',0):<6} {p.get('f2',0):<6} {p.get('f3',0):<6} {p.get('f4',0):<6} "
              f"{p.get('duration_ms',0):<8}")


def _cmd_default_profile(args):
    """Generate and save the default voice profile JSON."""
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    profile = generate_default_profile()
    save_profile(profile, args.output)
    print(f"Default voice profile saved to {args.output}")
    print(f"  Speaker: {profile['speaker']}")
    print(f"  F₀ mean: {profile['f0_mean']} Hz")
    print(f"  Vowels: {', '.join(profile['vowels'].keys())}")


def _cmd_serve():
    """Launch the Streamlit web interface."""
    import subprocess
    import os

    app_path = os.path.join(os.path.dirname(__file__), "streamlit_app.py")
    if not os.path.exists(app_path):
        print("Error: streamlit_app.py not found. Run 'uv run streamlit run src/streamlit_app.py' directly.")
        sys.exit(1)

    print("Launching Streamlit web interface...")
    subprocess.run(["streamlit", "run", app_path] + sys.argv[2:])
