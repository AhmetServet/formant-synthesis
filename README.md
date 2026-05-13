# Formant Synthesis for Turkish

Klatt-style formant synthesizer for the Turkish language. Synthesizes speech from formant parameters (F₀, F₁–F₄) and can analyze voice recordings to extract formant profiles.

## Features

- **Full Klatt synthesizer** — cascade (vowels) + parallel (fricatives/plosives) branches
- **29 Turkish phonemes** — 8 vowels + 21 consonants with default formant values from acoustic literature
- **Voice analysis** — extract F₀ and F₁–F₄ from WAV recordings using LPC
- **Sentence synthesis** — text-to-phoneme with coarticulation (smooth formant transitions)
- **Voice profiles** — capture and reproduce a specific human voice
- **Web UI** — interactive Streamlit interface with formant sliders

## Quick Start

```bash
uv sync
uv run formant synthesize "Merhaba dünya" -o hello.wav
uv run formant serve  # Launch web UI
```

## Documentation

Full theory and usage documentation: [docs/index.html](docs/index.html)
