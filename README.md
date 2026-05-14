# Formant Synthesis for Turkish

Klatt-style formant synthesizer for the Turkish language. Synthesizes speech from formant parameters (F₀, F₁–F₄) using cascade and parallel resonator branches.

## Features

- **Full Klatt synthesizer** — cascade (vowels, sonorants) + parallel (fricatives, plosives) branches
- **29 Turkish phonemes** — 8 vowels + 21 consonants with default formant values from acoustic literature
- **Sentence synthesis** — text-to-phoneme with coarticulation (cross-fade transitions) and automatic closure insertion for plosives
- **Web UI** — interactive Streamlit interface with per-vowel formant sliders

## Quick Start

```bash
uv sync
uv run formant synthesize "Merhaba dünya" -o obj/hello.wav
uv run formant serve  # Launch web UI
```

## Documentation

Full theory and usage documentation: [docs/index.html](docs/index.html)
