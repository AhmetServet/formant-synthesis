"""Klatt-style cascade/parallel formant synthesizer."""

import numpy as np
from scipy.signal import lfilter


class FormantSynthesizer:
    """Klatt-style formant synthesizer with cascade and parallel branches."""

    def __init__(self, sample_rate: int = 22050):
        self.sample_rate = sample_rate

    # ═══════════════════════════════════════════════════════════════
    # Excitation sources
    # ═══════════════════════════════════════════════════════════════

    def glottal_source(
        self, duration: float, f0: float, open_quotient: float = 0.5,
        flutter_amount: float = 0.02,
    ) -> np.ndarray:
        """Generate a train of glottal pulses (voiced excitation).

        Uses the polynomial pulse model: f(t) = 3t² − 2t³ giving a smooth,
        asymmetric pulse shape with −12 dB/oct spectral roll-off.
        """
        n_samples = int(duration * self.sample_rate)
        if n_samples < 1 or f0 <= 0:
            return np.zeros(max(n_samples, 1), dtype=np.float32)

        period = self.sample_rate / f0
        signal = np.zeros(n_samples, dtype=np.float32)
        idx = 0

        while idx < n_samples:
            # Apply flutter — random period variation for naturalness
            jitter = 1.0 + flutter_amount * (2 * np.random.random() - 1)
            current_period = int(period * jitter)
            if current_period < 2:
                current_period = int(period)

            open_len = max(1, int(open_quotient * current_period))
            # Polynomial glottal pulse
            t_ramp = np.linspace(0, 1, open_len, endpoint=False)
            pulse = 3 * t_ramp ** 2 - 2 * t_ramp ** 3

            remaining = n_samples - idx
            copy_len = min(current_period, remaining)
            if open_len <= copy_len:
                signal[idx : idx + open_len] = pulse[:copy_len]
            else:
                signal[idx:idx + copy_len] = pulse[:copy_len]

            idx += current_period

        signal /= max(np.max(np.abs(signal)), 1e-10)
        return signal

    def noise_source(self, duration: float) -> np.ndarray:
        """Generate white noise (unvoiced excitation)."""
        n_samples = int(duration * self.sample_rate)
        if n_samples < 1:
            return np.zeros(1, dtype=np.float32)
        return np.random.normal(0, 1, n_samples).astype(np.float32)

    # ═══════════════════════════════════════════════════════════════
    # Digital resonator (second-order IIR)
    # ═══════════════════════════════════════════════════════════════

    @staticmethod
    def _resonator_coefficients(
        freq: float, bandwidth: float, sample_rate: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Compute biquad coefficients for a formant resonator.

        H(z) = 1 / (1 − 2·r·cos(θ)·z⁻¹ + r²·z⁻²)

        where r = exp(−π·BW/fs), θ = 2π·f/fs.
        """
        if freq <= 0 or bandwidth <= 0:
            # Pass-through
            return np.array([1.0], dtype=np.float64), np.array([1.0], dtype=np.float64)
        r = np.exp(-np.pi * bandwidth / sample_rate)
        theta = 2 * np.pi * freq / sample_rate
        b = np.array([1.0], dtype=np.float64)
        a = np.array([1.0, -2.0 * r * np.cos(theta), r ** 2], dtype=np.float64)
        return b, a

    def apply_resonator(
        self, signal: np.ndarray, freq: float, bandwidth: float,
        gain: float = 1.0, normalize: bool = False,
    ) -> np.ndarray:
        """Filter signal through a single formant resonator.

        Args:
            normalize: If True, compensate for peak resonance gain (1−r²)
                       so each resonator has unity gain at its center frequency.
                       Used in parallel branch; skipped in cascade.
        """
        b, a = self._resonator_coefficients(freq, bandwidth, self.sample_rate)
        output = lfilter(b, a, signal)
        if normalize:
            r = np.exp(-np.pi * bandwidth / self.sample_rate)
            norm = (1.0 - r ** 2) if r < 1.0 else 1.0
            output = norm * output
        return gain * output.astype(np.float32)

    # ═══════════════════════════════════════════════════════════════
    # Cascade branch (vowels, sonorants)
    # ═══════════════════════════════════════════════════════════════

    def cascade_branch(
        self, source: np.ndarray, formants: list[tuple[float, float]],
    ) -> np.ndarray:
        """Connect formant resonators in series (no per-stage normalization).

        The natural cascade produces the correct spectral tilt for vowels
        without needing explicit amplitude control per formant.
        """
        signal = source.copy()
        for freq, bw in formants:
            signal = self.apply_resonator(signal, freq, bw, normalize=False)
        return signal

    # ═══════════════════════════════════════════════════════════════
    # Parallel branch (fricatives, plosives)
    # ═══════════════════════════════════════════════════════════════

    def parallel_branch(
        self, source: np.ndarray,
        formants: list[tuple[float, float, float]],
    ) -> np.ndarray:
        """Connect formant resonators in parallel with independent gains.

        Each resonator is normalized to unity at its center frequency
        so gains directly control the relative amplitude of each formant.
        """
        output = np.zeros_like(source, dtype=np.float32)
        for freq, bw, gain in formants:
            output += self.apply_resonator(source, freq, bw, gain, normalize=True)
        return output

    # ═══════════════════════════════════════════════════════════════
    # Radiation filter
    # ═══════════════════════════════════════════════════════════════

    @staticmethod
    def radiation_filter(signal: np.ndarray) -> np.ndarray:
        """Apply lip radiation characteristic (+6 dB/oct above ~200 Hz).

        Implemented as a first-difference: y[n] = x[n] − 0.97·x[n−1].
        This compensates for the −12 dB/oct glottal roll-off, resulting
        in a net −6 dB/oct spectral tilt.
        """
        b = np.array([1.0, -0.97], dtype=np.float64)
        a = np.array([1.0], dtype=np.float64)
        return lfilter(b, a, signal).astype(np.float32)

    # ═══════════════════════════════════════════════════════════════
    # Amplitude envelope
    # ═══════════════════════════════════════════════════════════════

    @staticmethod
    def amplitude_envelope(
        n_samples: int, attack_ms: float = 10.0, release_ms: float = 30.0,
        sample_rate: int = 22050,
    ) -> np.ndarray:
        """Generate a linear attack/release amplitude envelope.

        Returns an array of shape (n_samples,) ramping 0→1→0.
        """
        attack = int(attack_ms / 1000.0 * sample_rate)
        release = int(release_ms / 1000.0 * sample_rate)

        envelope = np.ones(n_samples, dtype=np.float32)
        if attack > 0 and attack < n_samples:
            envelope[:attack] = np.linspace(0, 1, attack, dtype=np.float32)
        if release > 0 and release < n_samples:
            envelope[-release:] = np.linspace(1, 0, release, dtype=np.float32)
        return envelope

    # ═══════════════════════════════════════════════════════════════
    # Single phoneme synthesis
    # ═══════════════════════════════════════════════════════════════

    def synthesize_phoneme(self, params: dict, duration: float) -> np.ndarray:
        """Synthesize a single phoneme from its parameter dictionary.

        Expected keys in params:
            type: 'vowel' | 'fricative' | 'plosive' | 'nasal' | 'liquid' | 'approximant' | 'glottal'
            f1, f2, f3, f4: Formant frequencies (Hz)
            b1, b2, b3, b4: Formant bandwidths (Hz)
            f0: Fundamental frequency (Hz, default 120)
            av: Amplitude of voicing (0–1, default 0.7)
            af: Amplitude of frication (0–1, default 0.0)
            ah: Amplitude of aspiration (0–1, default 0.0)
            open_quotient: Glottal open quotient (default 0.5)
        """
        ptype = params.get("type", "vowel")
        n_samples = int(duration * self.sample_rate)

        # Silence — return zeros
        if ptype == "silence":
            return np.zeros(n_samples, dtype=np.float32)

        f0 = params.get("f0", 120.0)
        av = params.get("av", 0.7)
        af = params.get("af", 0.0)
        ah = params.get("ah", 0.0)
        oq = params.get("open_quotient", 0.5)

        formant_freqs = [
            params.get("f1", 500.0),
            params.get("f2", 1500.0),
            params.get("f3", 2500.0),
            params.get("f4", 3500.0),
        ]
        formant_bws = [
            params.get("b1", 60.0),
            params.get("b2", 80.0),
            params.get("b3", 150.0),
            params.get("b4", 200.0),
        ]

        # Build cascade formant list (freq, bw)
        cascade_formants = list(zip(formant_freqs, formant_bws))
        # Build parallel formant list (freq, bw, gain)
        parallel_formants = [(f, bw, 0.25) for f, bw in cascade_formants]

        if ptype in ("vowel", "liquid", "approximant", "nasal"):
            # Cascade: voiced excitation → resonators → radiation
            source = self.glottal_source(duration, f0, oq)
            output = self.cascade_branch(source, cascade_formants)
            output = self.radiation_filter(output)
            output_rms = float(np.sqrt(np.mean(output ** 2)))
            if output_rms > 1e-10:
                output = output * (av * 0.3 / output_rms)

        elif ptype == "fricative":
            if af > 0 and av > 0:
                voiced = self.glottal_source(duration, f0, oq)
                noise = self.noise_source(duration)
                source = av * voiced + af * noise
            elif af > 0:
                source = af * self.noise_source(duration)
            else:
                source = av * self.glottal_source(duration, f0, oq)
            # Fricatives use only high formants (F3, F4) — skip F1/F2
            fricative_formants = [
                (f, bw, g) for (f, bw, g) in parallel_formants[2:]
                if f > 1500
            ]
            if not fricative_formants:
                fricative_formants = parallel_formants[-2:]
            output = self.parallel_branch(source, fricative_formants)
            output = self.radiation_filter(output)
            output_rms = float(np.sqrt(np.mean(output ** 2)))
            if output_rms > 1e-10:
                output = output * (0.08 / output_rms)

        elif ptype == "closure":
            # Closure silence before plosives — near-silent buzz if voiced
            if av > 0:
                source = self.glottal_source(duration, f0, oq)
                output = self.cascade_branch(source, cascade_formants)
                output_rms = float(np.sqrt(np.mean(output ** 2)))
                if output_rms > 1e-10:
                    output = output * (av * 0.05 / output_rms)
            else:
                output = np.zeros(n_samples, dtype=np.float32)

        elif ptype == "plosive":
            # Burst at start, release fills the rest
            burst_ms = min(55.0, duration * 1000 * 0.6)
            burst_samples = int(burst_ms / 1000.0 * self.sample_rate)
            burst_samples = max(1, min(burst_samples, n_samples))
            output = np.zeros(n_samples, dtype=np.float32)
            noise = self.noise_source(burst_ms / 1000.0)
            burst_output = self.parallel_branch(noise, parallel_formants)
            burst_output = self.radiation_filter(burst_output)
            burst_rms = float(np.sqrt(np.mean(burst_output ** 2)))
            if burst_rms > 1e-10:
                burst_output = burst_output * (max(af, 0.3) * 0.8 / burst_rms)
            burst_len = min(len(burst_output), burst_samples)
            output[:burst_len] = burst_output[:burst_len]
            # Release: light aspiration for the remaining part
            if burst_samples < n_samples - 2:
                tail_samples = n_samples - burst_samples
                tail = self.noise_source(tail_samples / self.sample_rate)
                tail_filtered = self.parallel_branch(tail, parallel_formants)
                tail_filtered = self.radiation_filter(tail_filtered)
                tail_rms = float(np.sqrt(np.mean(tail_filtered ** 2)))
                if tail_rms > 1e-10:
                    tail_filtered = tail_filtered * (max(af, 0.3) * 0.15 / tail_rms)
                copy_len = min(len(tail_filtered), tail_samples)
                output[burst_samples:burst_samples + copy_len] = tail_filtered[:copy_len]
            if av > 0 and params.get("voiced", False):
                voicing = self.glottal_source(duration, f0, oq)
                voiced_out = self.cascade_branch(voicing, cascade_formants)
                voiced_out = self.radiation_filter(voiced_out)
                voiced_rms = float(np.sqrt(np.mean(voiced_out ** 2)))
                if voiced_rms > 1e-10:
                    voiced_out = voiced_out * (av * 0.2 / voiced_rms)
                output = output + voiced_out

        elif ptype == "glottal":
            # /h/ — aspiration noise through cascade
            source = self.noise_source(duration)
            output = self.cascade_branch(source, cascade_formants)
            output = self.radiation_filter(output)
            output_rms = float(np.sqrt(np.mean(output ** 2)))
            if output_rms > 1e-10:
                output = output * (max(ah, 0.2) * 0.35 / output_rms)

        else:
            # Fallback: treat as vowel
            source = self.glottal_source(duration, f0, oq)
            output = self.cascade_branch(source, cascade_formants)
            output = self.radiation_filter(output)
            output_rms = float(np.sqrt(np.mean(output ** 2)))
            if output_rms > 1e-10:
                output = output * (0.2 / output_rms)

        # Apply amplitude envelope
        attack = params.get("attack_ms", 10.0)
        release = params.get("release_ms", 30.0)
        envelope = self.amplitude_envelope(n_samples, attack, release, self.sample_rate)
        output = output * envelope

        # Cap peak to 1.0 so normalize doesn't crush everything else
        peak = float(np.max(np.abs(output)))
        if peak > 1.0:
            output = output / peak

        return output.astype(np.float32)

    # ═══════════════════════════════════════════════════════════════
    # Phoneme sequence synthesis (with coarticulation)
    # ═══════════════════════════════════════════════════════════════

    def synthesize_sequence(
        self,
        phonemes: list[dict],
        transition_ms: float = 50.0,
    ) -> np.ndarray:
        """Synthesize a sequence of phonemes with smooth formant transitions.

        Each phoneme dict must contain at minimum:
            - duration_ms: phoneme duration in milliseconds
            - All keys needed by synthesize_phoneme() (f0, f1-f4, etc.)

        Coarticulation: consecutive phonemes are cross-faded over the
        transition region to produce smooth-sounding formant transitions.
        """
        if not phonemes:
            return np.zeros(0, dtype=np.float32)

        segments = []
        for p in phonemes:
            dur_s = p.get("duration_ms", 100.0) / 1000.0
            seg = self.synthesize_phoneme(p, dur_s)
            segments.append(seg)

        transition_samples = int(transition_ms / 1000.0 * self.sample_rate)

        result = segments[0]
        for i in range(1, len(segments)):
            cross_len = min(transition_samples, len(result), len(segments[i]))
            if cross_len >= 4:
                t = np.linspace(0, 1, cross_len)
                blend = (1 - t) * result[-cross_len:] + t * segments[i][:cross_len]
                result = np.concatenate([
                    result[:-cross_len],
                    blend.astype(np.float32),
                    segments[i][cross_len:],
                ])
            else:
                result = np.concatenate([result, segments[i]])

        return result.astype(np.float32)
