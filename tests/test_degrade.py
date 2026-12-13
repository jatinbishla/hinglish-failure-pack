import wave

import numpy as np
import pytest

from failurepack import degrade

needs_ffmpeg = pytest.mark.skipif(not degrade.have_ffmpeg(), reason="ffmpeg not installed")


def tone(seconds: float = 2.0, rate: int = 16000) -> np.ndarray:
    t = np.arange(int(seconds * rate)) / rate
    return (0.3 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sin(2 * np.pi * 1300 * t)).astype(np.float32)


@pytest.fixture
def clean_wav(tmp_path):
    p = tmp_path / "clean.wav"
    degrade.write_wav(p, tone(), 16000)
    return p


def test_noise_snr_is_10db():
    x = tone()
    y = degrade.add_noise(x, 10.0, seed=1)
    assert abs(degrade.measure_snr_db(x, y) - 10.0) < 0.3


def test_noise_is_seeded():
    x = tone()
    assert np.array_equal(degrade.add_noise(x, 10, 3), degrade.add_noise(x, 10, 3))
    assert not np.array_equal(degrade.add_noise(x, 10, 3), degrade.add_noise(x, 10, 4))


def test_drop_frames_rate_and_seed():
    x = np.ones(16000 * 10, dtype=np.float32)
    y = degrade.drop_frames(x, 16000, 0.05, seed=0)
    frame = 320
    zeroed = sum(1 for i in range(len(x) // frame) if not y[i * frame:(i + 1) * frame].any())
    assert zeroed == round(500 * 0.05)
    assert np.array_equal(y, degrade.drop_frames(x, 16000, 0.05, seed=0))


def test_unknown_condition(tmp_path, clean_wav):
    with pytest.raises(ValueError):
        degrade.degrade(clean_wav, tmp_path / "o.wav", "bogus")


def test_clean_and_noise_conditions(tmp_path, clean_wav):
    out = tmp_path / "n.wav"
    degrade.degrade(clean_wav, out, "noise10", seed=2)
    x, _ = degrade.read_wav(clean_wav)
    y, rate = degrade.read_wav(out)
    assert rate == 16000 and len(y) == len(x)
    assert abs(degrade.measure_snr_db(x, y) - 10.0) < 0.5
    degrade.degrade(clean_wav, tmp_path / "c.wav", "clean")
    assert (tmp_path / "c.wav").read_bytes() == clean_wav.read_bytes()


@needs_ffmpeg
@pytest.mark.parametrize("cond", ["tel_mulaw", "tel_loss5"])
def test_telephone_conditions(tmp_path, clean_wav, cond):
    out = tmp_path / f"{cond}.wav"
    degrade.degrade(clean_wav, out, cond, seed=5)
    with wave.open(str(out)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
    x, _ = degrade.read_wav(clean_wav)
    y, _ = degrade.read_wav(out)
    assert abs(len(y) - len(x)) < 400
    assert not np.array_equal(x[: len(y)], y[: len(x)])
    # mu-law keeps a 220 Hz tone: correlation stays high away from dropped frames
    if cond == "tel_mulaw":
        n = min(len(x), len(y))
        assert np.corrcoef(x[:n], y[:n])[0, 1] > 0.9
