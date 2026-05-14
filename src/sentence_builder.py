"""Sentence builder — converts Turkish text to phoneme sequences."""

import re

from .phonemes import build_phoneme_params, get_phoneme, VOWELS


# ── Grapheme-to-phoneme: Turkish has a highly phonemic orthography ─
# Most characters map directly to their phoneme. Exceptions handled below.

# Characters that are not mapped to phonemes (punctuation, etc.)
_IGNORE_CHARS = set(" \t\r\n'’")

# Punctuation that introduces pauses
_PAUSE_CHARS = {
    ".": 400,   # period → long pause (ms)
    "!": 400,
    "?": 350,
    ",": 200,   # comma → short pause
    ";": 250,
    ":": 250,
    "…": 400,
}

# Characters that map to silence/pause without being a phoneme
_SILENCE_CHARS = set("_-—")


def _is_vowel(char: str) -> bool:
    """Check if a character represents a vowel."""
    return char.lower() in VOWELS


def _is_consonant(char: str) -> bool:
    """Check if a character represents a consonant (non-vowel letter)."""
    return get_phoneme(char) is not None and not _is_vowel(char)


# ═══════════════════════════════════════════════════════════════════
# Public API
# ═══════════════════════════════════════════════════════════════════

def text_to_phonemes(
    text: str,
    f0: float = 120.0,
    speed: float = 1.0,
    word_pause_ms: float = 80.0,
    profile_phonemes: dict[str, dict] | None = None,
    **overrides,
) -> list[dict]:
    """Convert Turkish text to a list of phoneme parameter dicts.

    Args:
        text: Turkish text to synthesize (e.g., "Merhaba dünya").
        f0: Fundamental frequency in Hz (pitch).
        speed: Speaking rate multiplier (1.0 = normal, 0.5 = slow, 2.0 = fast).
        word_pause_ms: Pause duration between words in milliseconds.
        profile_phonemes: Optional dict mapping chars to formant overrides
                          (from a voice profile). Applied per-phoneme.
        **overrides: Additional parameter overrides applied to all phonemes.

    Returns:
        List of phoneme parameter dicts ready for FormantSynthesizer.
    """
    phonemes = []
    chars = list(text)
    i = 0

    while i < len(chars):
        ch = chars[i]

        # ── Punctuation: insert pause ────────
        if ch in _PAUSE_CHARS:
            pause_ms = _PAUSE_CHARS[ch] / speed
            if pause_ms > 0:
                phonemes.append(_silence_phoneme(pause_ms))
            i += 1
            continue

        # ── Silence characters ───────────────
        if ch in _SILENCE_CHARS:
            phonemes.append(_silence_phoneme(120.0 / speed))
            i += 1
            continue

        # ── Ignore whitespace/etc ────────────
        if ch in _IGNORE_CHARS:
            # If it's a space, add a brief word boundary pause
            if ch == " " and phonemes and phonemes[-1].get("type") != "silence":
                wp = word_pause_ms / speed
                if wp > 0:
                    phonemes.append(_silence_phoneme(wp))
            i += 1
            continue

        # ── Special: ğ (soft g) ──────────────
        if ch.lower() == "ğ":
            i = _handle_soft_g(chars, i, phonemes, f0, speed, overrides)
            continue

        # ── Standard phoneme lookup ──────────
        phoneme = build_phoneme_params(ch.lower(), f0=f0, **overrides)
        if phoneme:
            # Apply voice-profile overrides for this specific character
            if profile_phonemes and ch.lower() in profile_phonemes:
                for k in ("f1", "f2", "f3", "f4", "b1", "b2", "b3", "b4"):
                    if k in profile_phonemes[ch.lower()]:
                        phoneme[k] = profile_phonemes[ch.lower()][k]
            # Adjust duration for speed
            if "duration_ms" in phoneme:
                phoneme["duration_ms"] = max(15, phoneme["duration_ms"] / speed)
            # Insert closure silence before plosives (stop burst needs a silence gap)
            if phoneme.get("type") == "plosive":
                closure_ms = 120.0 / speed
                phonemes.append(_closure_silence(closure_ms,
                    voiced=phoneme.get("voiced", False)))
            phonemes.append(phoneme)
        i += 1

    return phonemes


def text_to_audio(
    text: str,
    synthesizer,
    f0: float = 120.0,
    speed: float = 1.0,
    transition_ms: float = 50.0,
    word_pause_ms: float = 80.0,
    profile_phonemes: dict[str, dict] | None = None,
    **overrides,
) -> tuple[list[dict], "np.ndarray"]:  # noqa: F821
    """Full pipeline: text → phoneme sequence → synthesized audio.

    Args:
        text: Turkish text.
        synthesizer: A FormantSynthesizer instance.
        f0: Fundamental frequency (Hz).
        speed: Speaking rate multiplier.
        transition_ms: Cross-fade duration between phonemes.
        word_pause_ms: Pause between words (ms).
        profile_phonemes: Optional per-character formant overrides from voice profile.
        **overrides: Passed to text_to_phonemes.

    Returns:
        (phoneme_list, audio_samples) tuple.
    """
    phonemes = text_to_phonemes(text, f0=f0, speed=speed,
                                word_pause_ms=word_pause_ms,
                                profile_phonemes=profile_phonemes,
                                **overrides)
    audio = synthesizer.synthesize_sequence(phonemes, transition_ms=transition_ms)
    return phonemes, audio


# ═══════════════════════════════════════════════════════════════════
# Internal helpers
# ═══════════════════════════════════════════════════════════════════

def _silence_phoneme(duration_ms: float) -> dict:
    """Create a silence/pause phoneme."""
    return {
        "type": "silence",
        "f0": 0, "f1": 0, "f2": 0, "f3": 0, "f4": 0,
        "b1": 500, "b2": 500, "b3": 500, "b4": 500,
        "av": 0.0, "af": 0.0, "ah": 0.0,
        "duration_ms": max(10, duration_ms),
        "attack_ms": int(max(5, duration_ms * 0.3)),
        "release_ms": int(max(5, duration_ms * 0.3)),
    }


def _closure_silence(duration_ms: float, voiced: bool = False) -> dict:
    """Create closure silence before a plosive.
    
    Unvoiced: complete silence.
    Voiced: very low-amplitude buzz (vocal folds continue vibrating).
    """
    if voiced:
        return {
            "type": "closure",
            "f1": 200, "f2": 1200, "f3": 2400, "f4": 3400,
            "b1": 500, "b2": 500, "b3": 500, "b4": 500,
            "av": 0.08, "af": 0.0, "ah": 0.0,
            "f0": 100,
            "duration_ms": max(10, duration_ms),
            "attack_ms": 5,
            "release_ms": 10,
        }
    return {
        "type": "silence",
        "f0": 0, "f1": 0, "f2": 0, "f3": 0, "f4": 0,
        "b1": 500, "b2": 500, "b3": 500, "b4": 500,
        "av": 0.0, "af": 0.0, "ah": 0.0,
        "duration_ms": max(10, duration_ms),
        "attack_ms": 5,
        "release_ms": 10,
    }


def _handle_soft_g(
    chars: list, idx: int, phonemes: list[dict],
    f0: float, speed: float, overrides: dict,
) -> int:
    """Handle the soft g (ğ), which behaves differently by context.

    Between front vowels (i, e, ü, ö): realized as [j] (like 'y').
    Between back vowels (a, ı, u, o): lengthens the preceding vowel.
    Word-finally or before a consonant: lengthens the preceding vowel.
    At word start: super rare in Turkish, treat as approximant.
    """
    # Check surrounding context
    prev_char = chars[idx - 1] if idx > 0 else ""
    next_char = chars[idx + 1] if idx + 1 < len(chars) else ""

    prev_is_vowel = _is_vowel(prev_char)
    next_is_vowel = _is_vowel(next_char)

    if prev_is_vowel and next_is_vowel:
        # Intervocalic: lengthen the preceding vowel, ğ becomes silent/approximant
        # Extend previous phoneme's duration
        if phonemes and phonemes[-1].get("type") == "vowel":
            extra_ms = 60.0 / speed
            phonemes[-1]["duration_ms"] = phonemes[-1].get("duration_ms", 100) + extra_ms

        # Add a very light approximant
        front_vowels = {"i", "e", "ü", "ö"}
        if prev_char.lower() in front_vowels:
            # Front context → [j]-like realization
            params = build_phoneme_params("y", f0=f0, **overrides)
            params["duration_ms"] = max(15, 40.0 / speed)
            params["av"] = 0.2  # reduced voicing
            phonemes.append(params)
        # else back context → no consonant, just vowel lengthening (handled above)

    elif prev_is_vowel:
        # Word-final or before consonant: lengthen preceding vowel only
        if phonemes and phonemes[-1].get("type") == "vowel":
            extra_ms = 100.0 / speed
            phonemes[-1]["duration_ms"] = phonemes[-1].get("duration_ms", 100) + extra_ms

    else:
        # Fallback: treat as a light approximant
        params = build_phoneme_params("ğ", f0=f0, **overrides)
        params["duration_ms"] = max(15, params.get("duration_ms", 50) / speed)
        phonemes.append(params)

    return idx + 1
