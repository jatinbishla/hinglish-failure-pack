"""Telephone-style audio degradation (self-contained, seeded, offline).

Conditions:
    clean      16 kHz mono wav, unchanged
    tel_mulaw  G.711 mu-law at 8 kHz roundtrip via ffmpeg
    tel_loss5  tel_mulaw plus 5% random 20 ms frame loss (zeroed frames)
    noise10    clean plus white Gaussian noise at 10 dB SNR
"""

from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

CONDITIONS = ("clean", "tel_mulaw", "tel_loss5", "noise10")
DEGRADED = CONDITIONS[1:]
SAMPLE_RATE = 16000
FRAME_MS = 20
LOSS_RATE = 0.05
SNR_DB = 10.0


def have_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """Read a 16-bit mono wav as float32 in [-1, 1]."""
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise ValueError(f"{path}: expected 16-bit mono wav")
        rate = w.getframerate()
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0, rate


def write_wav(path: Path, samples: np.ndarray, rate: int) -> None:
    pcm = np.clip(np.round(samples * 32768.0), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


def mulaw_roundtrip(src: Path, dst: Path, rate: int = SAMPLE_RATE) -> None:
    """Encode to 8 kHz mu-law with ffmpeg, decode back to `rate` 16-bit mono."""
    tmp = dst.with_suffix(".ulaw.wav")
    base = ["ffmpeg", "-y", "-loglevel", "error"]
    try:
        subprocess.run(
            base + ["-i", str(src), "-ar", "8000", "-ac", "1", "-c:a", "pcm_mulaw", str(tmp)],
            check=True,
        )
        subprocess.run(
            base + ["-i", str(tmp), "-ar", str(rate), "-ac", "1", "-c:a", "pcm_s16le", str(dst)],
            check=True,
        )
    finally:
        tmp.unlink(missing_ok=True)


def drop_frames(samples: np.ndarray, rate: int, loss: float, seed: int) -> np.ndarray:
    """Zero out a random fraction of FRAME_MS frames (at least one when loss > 0)."""
    out = samples.copy()
    frame = int(rate * FRAME_MS / 1000)
    n_frames = len(out) // frame
    if n_frames == 0 or loss <= 0:
        return out
    rng = np.random.default_rng(seed)
    n_drop = max(1, int(round(n_frames * loss)))
    for idx in rng.choice(n_frames, size=min(n_drop, n_frames), replace=False):
        out[idx * frame:(idx + 1) * frame] = 0.0
    return out


def add_noise(samples: np.ndarray, snr_db: float, seed: int) -> np.ndarray:
    """Add white Gaussian noise so that signal power / noise power = snr_db."""
    rng = np.random.default_rng(seed)
    power = float(np.mean(samples.astype(np.float64) ** 2))
    noise_power = power / (10 ** (snr_db / 10))
    noise = rng.normal(0.0, np.sqrt(noise_power), size=samples.shape)
    return (samples + noise).astype(np.float32)


def measure_snr_db(clean: np.ndarray, noisy: np.ndarray) -> float:
    """SNR of `noisy` relative to `clean` (same length)."""
    c = clean.astype(np.float64)
    noise = noisy.astype(np.float64) - c
    return float(10 * np.log10(np.mean(c ** 2) / np.mean(noise ** 2)))


def degrade(src: Path, dst: Path, condition: str, seed: int = 0) -> None:
    """Write `src` degraded with `condition` to `dst`."""
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}; choose from {CONDITIONS}")
    if condition == "clean":
        shutil.copyfile(src, dst)
        return
    if condition == "noise10":
        samples, rate = read_wav(src)
        write_wav(dst, np.clip(add_noise(samples, SNR_DB, seed), -1.0, 1.0), rate)
        return
    mulaw_roundtrip(src, dst)
    if condition == "tel_loss5":
        samples, rate = read_wav(dst)
        write_wav(dst, drop_frames(samples, rate, LOSS_RATE, seed), rate)
