"""Turkish phoneme definitions with formant parameters.

Each phoneme is a dictionary with the keys expected by FormantSynthesizer.
Values are derived from acoustic phonetics literature for Turkish.
All values can be overridden by a voice profile JSON.
"""

# ═══════════════════════════════════════════════════════════════════
# Default settings shared across phonemes
# ═══════════════════════════════════════════════════════════════════

_DEFAULT_SETTINGS = {
    "f0": 120.0,
    "open_quotient": 0.5,
    "attack_ms": 10.0,
    "release_ms": 30.0,
}

# ═══════════════════════════════════════════════════════════════════
# Vowels — 8 Turkish vowels
# ═══════════════════════════════════════════════════════════════════

VOWELS: dict[str, dict] = {
    # ── Back vowels ─────────────────────────
    "a": {
        "char": "a", "ipa": "a", "type": "vowel",
        "f1": 750, "f2": 1200, "f3": 2450, "f4": 3500,
        "b1": 70,  "b2": 80,   "b3": 150,  "b4": 200,
        "av": 0.7, "duration_ms": 180,
        "height": "low", "backness": "back", "rounded": False,
    },
    "ı": {
        "char": "ı", "ipa": "ɯ", "type": "vowel",
        "f1": 400, "f2": 1500, "f3": 2350, "f4": 3400,
        "b1": 50,  "b2": 80,   "b3": 140,  "b4": 190,
        "av": 0.7, "duration_ms": 150,
        "height": "high", "backness": "back", "rounded": False,
    },
    "o": {
        "char": "o", "ipa": "o", "type": "vowel",
        "f1": 500, "f2": 900,  "f3": 2400, "f4": 3400,
        "b1": 60,  "b2": 60,   "b3": 130,  "b4": 180,
        "av": 0.7, "duration_ms": 180,
        "height": "low", "backness": "back", "rounded": True,
    },
    "u": {
        "char": "u", "ipa": "u", "type": "vowel",
        "f1": 350, "f2": 800,  "f3": 2300, "f4": 3300,
        "b1": 50,  "b2": 50,   "b3": 120,  "b4": 170,
        "av": 0.7, "duration_ms": 160,
        "height": "high", "backness": "back", "rounded": True,
    },
    # ── Front vowels ────────────────────────
    "e": {
        "char": "e", "ipa": "e", "type": "vowel",
        "f1": 500, "f2": 1800, "f3": 2500, "f4": 3600,
        "b1": 60,  "b2": 90,   "b3": 150,  "b4": 210,
        "av": 0.7, "duration_ms": 160,
        "height": "low", "backness": "front", "rounded": False,
    },
    "i": {
        "char": "i", "ipa": "i", "type": "vowel",
        "f1": 300, "f2": 2200, "f3": 2800, "f4": 3700,
        "b1": 60,  "b2": 100,  "b3": 180,  "b4": 230,
        "av": 0.7, "duration_ms": 150,
        "height": "high", "backness": "front", "rounded": False,
    },
    "ö": {
        "char": "ö", "ipa": "ø", "type": "vowel",
        "f1": 450, "f2": 1550, "f3": 2450, "f4": 3500,
        "b1": 50,  "b2": 90,   "b3": 140,  "b4": 200,
        "av": 0.7, "duration_ms": 160,
        "height": "low", "backness": "front", "rounded": True,
    },
    "ü": {
        "char": "ü", "ipa": "y", "type": "vowel",
        "f1": 300, "f2": 1800, "f3": 2400, "f4": 3400,
        "b1": 50,  "b2": 80,   "b3": 140,  "b4": 190,
        "av": 0.7, "duration_ms": 150,
        "height": "high", "backness": "front", "rounded": True,
    },
}

# ═══════════════════════════════════════════════════════════════════
# Consonants — 21 Turkish consonants
# ═══════════════════════════════════════════════════════════════════

CONSONANTS: dict[str, dict] = {
    # ── Plosives (stops) ────────────────────
    # Burst spectrum differs by place: labial=low, alveolar=mid, velar=mid-high
    "p": {
        "char": "p", "ipa": "p", "type": "plosive",
        "f1": 500, "f2": 1000, "f3": 2500, "f4": 3500,
        "b1": 200, "b2": 200,  "b3": 300,  "b4": 400,
        "av": 0.0, "af": 0.5,  "voiced": True,
        "duration_ms": 120, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 800,
    },
    "b": {
        "char": "b", "ipa": "b", "type": "plosive",
        "f1": 500, "f2": 1000, "f3": 2500, "f4": 3500,
        "b1": 200, "b2": 200,  "b3": 300,  "b4": 400,
        "av": 0.25, "af": 0.4, "voiced": True,
        "duration_ms": 120, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 800,
    },
    "t": {
        "char": "t", "ipa": "t", "type": "plosive",
        "f1": 400, "f2": 1800, "f3": 3000, "f4": 4000,
        "b1": 300, "b2": 300,  "b3": 400,  "b4": 500,
        "av": 0.0, "af": 0.6,  "voiced": True,
        "duration_ms": 130, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 1800,
    },
    "d": {
        "char": "d", "ipa": "d", "type": "plosive",
        "f1": 400, "f2": 1800, "f3": 3000, "f4": 4000,
        "b1": 300, "b2": 300,  "b3": 400,  "b4": 500,
        "av": 0.25, "af": 0.4, "voiced": True,
        "duration_ms": 130, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 1800,
    },
    "k": {
        "char": "k", "ipa": "k", "type": "plosive",
        "f1": 400, "f2": 2000, "f3": 3000, "f4": 3800,
        "b1": 300, "b2": 300,  "b3": 400,  "b4": 500,
        "av": 0.0, "af": 0.6,  "voiced": True,
        "duration_ms": 130, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 2000,
    },
    "g": {
        "char": "g", "ipa": "ɡ", "type": "plosive",
        "f1": 400, "f2": 2000, "f3": 3000, "f4": 3800,
        "b1": 300, "b2": 300,  "b3": 400,  "b4": 500,
        "av": 0.25, "af": 0.4, "voiced": True,
        "duration_ms": 130, "attack_ms": 2, "release_ms": 20,
        "loci_f2": 2000,
    },

    # ── Fricatives ──────────────────────────
    "f": {
        "char": "f", "ipa": "f", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 4000, "f4": 7000,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.0, "af": 0.45, "voiced": True,
        "duration_ms": 150, "attack_ms": 10, "release_ms": 30,
    },
    "v": {
        "char": "v", "ipa": "v", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 3500, "f4": 5000,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.15, "af": 0.45, "voiced": True,
        "duration_ms": 140, "attack_ms": 10, "release_ms": 25,
    },
    "s": {
        "char": "s", "ipa": "s", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 5000, "f4": 7000,
        "b1": 800, "b2": 800,  "b3": 500,  "b4": 700,
        "av": 0.0, "af": 0.5,  "voiced": True,
        "duration_ms": 170, "attack_ms": 10, "release_ms": 30,
    },
    "z": {
        "char": "z", "ipa": "z", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 4500, "f4": 6000,
        "b1": 800, "b2": 800,  "b3": 500,  "b4": 700,
        "av": 0.15, "af": 0.45, "voiced": True,
        "duration_ms": 160, "attack_ms": 10, "release_ms": 25,
    },
    "ş": {
        "char": "ş", "ipa": "ʃ", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 3000, "f4": 5000,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.0, "af": 0.5,  "voiced": True,
        "duration_ms": 170, "attack_ms": 10, "release_ms": 30,
    },
    "j": {
        "char": "j", "ipa": "ʒ", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 2500, "f4": 4500,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.15, "af": 0.45, "voiced": True,
        "duration_ms": 160, "attack_ms": 10, "release_ms": 25,
    },

    # ── Affricates ──────────────────────────
    "ç": {
        "char": "ç", "ipa": "tʃ", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 2500, "f4": 4500,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.0, "af": 0.5,  "voiced": True,
        "duration_ms": 140, "attack_ms": 5, "release_ms": 30,
    },
    "c": {
        "char": "c", "ipa": "dʒ", "type": "fricative",
        "f1": 300, "f2": 800,  "f3": 2500, "f4": 4500,
        "b1": 800, "b2": 800,  "b3": 400,  "b4": 600,
        "av": 0.15, "af": 0.4,  "voiced": True,
        "duration_ms": 140, "attack_ms": 5, "release_ms": 30,
    },

    # ── Nasals ──────────────────────────────
    "m": {
        "char": "m", "ipa": "m", "type": "nasal",
        "f1": 300, "f2": 1200, "f3": 2400, "f4": 3400,
        "b1": 120, "b2": 180,  "b3": 250,  "b4": 350,
        "av": 0.5, "af": 0.0,
        "duration_ms": 120, "attack_ms": 8, "release_ms": 20,
    },
    "n": {
        "char": "n", "ipa": "n", "type": "nasal",
        "f1": 300, "f2": 1600, "f3": 2600, "f4": 3500,
        "b1": 120, "b2": 180,  "b3": 250,  "b4": 350,
        "av": 0.5, "af": 0.0,
        "duration_ms": 120, "attack_ms": 8, "release_ms": 20,
    },

    # ── Liquids ─────────────────────────────
    "l": {
        "char": "l", "ipa": "l", "type": "liquid",
        "f1": 350, "f2": 1200, "f3": 2700, "f4": 3500,
        "b1": 100, "b2": 150,  "b3": 250,  "b4": 350,
        "av": 0.5, "af": 0.0,
        "duration_ms": 100, "attack_ms": 10, "release_ms": 20,
    },
    "r": {
        "char": "r", "ipa": "ɾ", "type": "liquid",
        "f1": 400, "f2": 1500, "f3": 2300, "f4": 3300,
        "b1": 100, "b2": 150,  "b3": 200,  "b4": 300,
        "av": 0.45, "af": 0.0,
        "duration_ms": 60, "attack_ms": 3, "release_ms": 15,
    },

    # ── Approximant ─────────────────────────
    "y": {
        "char": "y", "ipa": "j", "type": "approximant",
        "f1": 300, "f2": 2200, "f3": 3000, "f4": 3800,
        "b1": 80,  "b2": 120,  "b3": 200,  "b4": 300,
        "av": 0.45, "af": 0.0,
        "duration_ms": 100, "attack_ms": 10, "release_ms": 20,
    },

    # ── Glottal ─────────────────────────────
    "h": {
        "char": "h", "ipa": "h", "type": "glottal",
        "f1": 500, "f2": 1500, "f3": 2500, "f4": 3500,
        "b1": 300, "b2": 300,  "b3": 350,  "b4": 400,
        "av": 0.0, "af": 0.0,  "ah": 0.45,
        "duration_ms": 120, "attack_ms": 10, "release_ms": 25,
    },

    # ── Soft g (ğ) ──────────────────────────
    "ğ": {
        "char": "ğ", "ipa": "ɰ", "type": "approximant",
        "f1": 500, "f2": 1500, "f3": 2500, "f4": 3500,
        "b1": 150, "b2": 200,  "b3": 300,  "b4": 400,
        "av": 0.2, "af": 0.0,
        "duration_ms": 70, "attack_ms": 20, "release_ms": 30,
    },
}

# ═══════════════════════════════════════════════════════════════════
# Aggregation
# ═══════════════════════════════════════════════════════════════════

ALL_PHONEMES: dict[str, dict] = {**VOWELS, **CONSONANTS}


def get_phoneme(char: str) -> dict | None:
    """Look up a phoneme by its Turkish character (case-insensitive)."""
    return ALL_PHONEMES.get(char.lower())


def get_vowels() -> dict[str, dict]:
    """Return all vowel phonemes."""
    return dict(VOWELS)


def get_consonants() -> dict[str, dict]:
    """Return all consonant phonemes."""
    return dict(CONSONANTS)


def list_phoneme_chars() -> list[str]:
    """Return all available phoneme characters."""
    return sorted(ALL_PHONEMES.keys())


def build_phoneme_params(char: str, f0: float = 120.0, **overrides) -> dict:
    """Build a full parameter dict for a phoneme, with optional overrides.

    Merges _DEFAULT_SETTINGS, the phoneme defaults, and any overrides.
    """
    base = get_phoneme(char)
    if base is None:
        raise KeyError(f"Unknown phoneme: '{char}'. Available: {list_phoneme_chars()}")
    params = {**_DEFAULT_SETTINGS, **base}
    params["f0"] = f0
    params.update(overrides)
    return params


# ═══════════════════════════════════════════════════════════════════
# Voice profile support
# ═══════════════════════════════════════════════════════════════════

def load_voice_profile(path: str) -> dict:
    """Load a voice profile from a JSON file."""
    import json
    with open(path, "r") as f:
        profile = json.load(f)
    return profile


def save_voice_profile(profile: dict, path: str):
    """Save a voice profile to a JSON file."""
    import json
    with open(path, "w") as f:
        json.dump(profile, f, indent=2, ensure_ascii=False)


def apply_voice_profile(profile: dict) -> dict[str, dict]:
    """Merge a voice profile into the phoneme database.

    Returns a new dict of phoneme parameters with profile overrides applied.
    The voice profile's vowel formant data overwrites the defaults.
    """
    merged = {}
    profile_vowels = profile.get("vowels", {})
    profile_settings = {
        k: v for k, v in profile.items()
        if k in ("f0_mean", "f0_range", "open_quotient", "flutter", "spectral_tilt")
    }

    for char, base in ALL_PHONEMES.items():
        params = dict(base)
        # Apply global settings
        if "f0_mean" in profile_settings:
            params["f0"] = profile_settings["f0_mean"]
        if "open_quotient" in profile_settings:
            params["open_quotient"] = profile_settings["open_quotient"]

        # If this is a vowel and the profile has data for it, override formants
        if char in profile_vowels:
            vdata = profile_vowels[char]
            for key in ("f1", "f2", "f3", "f4", "b1", "b2", "b3", "b4"):
                if key in vdata:
                    params[key] = vdata[key]

        merged[char] = params

    return merged


def generate_default_profile() -> dict:
    """Generate a default voice profile from the built-in values."""
    profile = {
        "name": "default_turkish_male",
        "speaker": "male",
        "f0_mean": 120.0,
        "f0_range": [80, 160],
        "sample_rate": 22050,
        "vowels": {},
        "settings": {
            "open_quotient": 0.50,
            "spectral_tilt": 0,
            "flutter": 0.02,
        },
    }
    for char, params in VOWELS.items():
        profile["vowels"][char] = {
            "f1": params["f1"], "f2": params["f2"],
            "f3": params["f3"], "f4": params["f4"],
            "b1": params["b1"], "b2": params["b2"],
            "b3": params["b3"], "b4": params["b4"],
        }
    return profile
