"""Audio utilities — WAV I/O, normalization, spectrogram generation."""

from io import BytesIO
import os
from pathlib import Path
import tempfile

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.io import wavfile


# ═══════════════════════════════════════════════════════════════════
# WAV I/O
# ═══════════════════════════════════════════════════════════════════

def read_wav(path: str | Path) -> tuple[np.ndarray, int]:
    """Read a WAV file. Returns (samples_float32, sample_rate)."""
    sample_rate, data = wavfile.read(path)
    if data.dtype == np.int16:
        data = data.astype(np.float32) / 32768.0
    elif data.dtype == np.int32:
        data = data.astype(np.float32) / 2147483648.0
    elif data.dtype == np.float32:
        pass
    else:
        data = data.astype(np.float32) / np.iinfo(data.dtype).max
    if data.ndim > 1:
        data = data.mean(axis=1)  # stereo → mono
    return data.astype(np.float32), sample_rate


def write_wav(path, samples: np.ndarray, sample_rate: int):
    """Write float32 samples to a 16-bit WAV file or file-like object."""
    samples = np.asarray(samples, dtype=np.float32)
    samples = np.clip(samples, -1.0, 1.0)
    int_samples = (samples * 32767.0).astype(np.int16)

    if hasattr(path, "write"):
        # File-like object (e.g. BytesIO) — write via temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            wavfile.write(tmp_path, sample_rate, int_samples)
            with open(tmp_path, "rb") as f:
                path.write(f.read())
        finally:
            os.unlink(tmp_path)
    else:
        os.makedirs(os.path.dirname(str(path)) or ".", exist_ok=True)
        wavfile.write(str(path), sample_rate, int_samples)


# ═══════════════════════════════════════════════════════════════════
# Normalization
# ═══════════════════════════════════════════════════════════════════

def normalize(samples: np.ndarray, target_db: float = -3.0) -> np.ndarray:
    """Normalize audio to a target peak level in dBFS.
    0 dBFS = full scale, −3 dBFS is a safe default."""
    peak = np.max(np.abs(samples))
    if peak < 1e-10:
        return samples
    target_linear = 10.0 ** (target_db / 20.0)
    gain = target_linear / peak
    return samples * gain


def rms_db(samples: np.ndarray) -> float:
    """Compute RMS level in dBFS."""
    rms = np.sqrt(np.mean(samples ** 2))
    if rms < 1e-10:
        return -120.0
    return float(20.0 * np.log10(rms))


# ═══════════════════════════════════════════════════════════════════
# Spectrogram
# ═══════════════════════════════════════════════════════════════════

def compute_spectrogram(
    samples: np.ndarray,
    sample_rate: int,
    window_ms: float = 25.0,
    hop_ms: float = 10.0,
    fft_size: int | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute a magnitude spectrogram.
    Returns (times, freqs, magnitude_db)."""
    win_len = int(window_ms / 1000.0 * sample_rate)
    hop_len = int(hop_ms / 1000.0 * sample_rate)
    if fft_size is None:
        fft_size = 2 ** int(np.ceil(np.log2(win_len)))

    window = np.hanning(win_len)
    n_frames = (len(samples) - win_len) // hop_len + 1
    if n_frames < 1:
        raise ValueError("Audio too short for spectrogram parameters")

    spectrogram = np.zeros((fft_size // 2 + 1, n_frames), dtype=np.float64)
    for i in range(n_frames):
        start = i * hop_len
        frame = samples[start : start + win_len] * window
        spectrum = np.abs(np.fft.rfft(frame, n=fft_size))
        spectrogram[:, i] = spectrum

    spectrogram = np.maximum(spectrogram, 1e-15)
    magnitude_db = 20.0 * np.log10(spectrogram)
    times = np.arange(n_frames) * hop_ms / 1000.0
    freqs = np.fft.rfftfreq(fft_size, d=1.0 / sample_rate)
    return times, freqs, magnitude_db


def plot_spectrogram(
    samples: np.ndarray,
    sample_rate: int,
    title: str = "Spectrogram",
    max_freq: float | None = 5000.0,
) -> plt.Figure:
    """Generate a matplotlib spectrogram figure."""
    times, freqs, mag_db = compute_spectrogram(samples, sample_rate)

    fig, ax = plt.subplots(figsize=(10, 4))
    dyn_range = 60.0
    vmin = np.max(mag_db) - dyn_range

    ax.pcolormesh(times, freqs, mag_db, vmin=vmin, vmax=np.max(mag_db),
                  shading="auto", cmap="inferno")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Frequency (Hz)")
    ax.set_title(title)
    if max_freq:
        ax.set_ylim(0, max_freq)
    fig.tight_layout()
    return fig


def spectrogram_to_bytes(
    samples: np.ndarray,
    sample_rate: int,
    title: str = "Spectrogram",
    fmt: str = "png",
) -> bytes:
    """Render spectrogram to PNG bytes (for web/streamlit display)."""
    fig = plot_spectrogram(samples, sample_rate, title=title)
    buf = BytesIO()
    fig.savefig(buf, format=fmt, dpi=100)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def save_spectrogram(
    samples: np.ndarray,
    sample_rate: int,
    output_path: str | Path,
    title: str = "Spectrogram",
):
    """Save a spectrogram image to disk."""
    fig = plot_spectrogram(samples, sample_rate, title=title)
    fig.savefig(str(output_path), dpi=150, bbox_inches="tight")
    plt.close(fig)


# ═══════════════════════════════════════════════════════════════════
# Resampling
# ═══════════════════════════════════════════════════════════════════

def resample(samples: np.ndarray, orig_rate: int, target_rate: int) -> np.ndarray:
    """Resample audio to a new sample rate using Fourier method."""
    from scipy.signal import resample as scipy_resample
    if orig_rate == target_rate:
        return samples.copy()
    n_target = int(len(samples) * target_rate / orig_rate)
    return scipy_resample(samples, n_target).astype(np.float32)
