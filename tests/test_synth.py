import json
import shutil
import subprocess
import sys
import wave

import pytest

from failurepack import degrade, synth

LISTING = """\
Alex                en_US    # Most people recognize me by my voice.
Lekha               hi_IN    # नमस्ते, मेरा नाम लेखा है
Rishi               en_IN    # Hello, my name is Rishi.
Eddy (English (US)) en_US    # Hello, my name is Eddy.
"""

needs_audio = pytest.mark.skipif(
    shutil.which("say") is None or not degrade.have_ffmpeg(),
    reason="macOS `say` and/or ffmpeg not available",
)


def test_parse_voices_handles_spaces_and_locales():
    voices = synth.parse_voices(LISTING)
    assert [v.name for v in voices] == ["Alex", "Lekha", "Rishi", "Eddy (English (US))"]
    assert voices[1].locale == "hi_IN"


def test_pick_voice_policy():
    voices = synth.parse_voices(LISTING)
    assert synth.pick_voice(voices, "mera bill 150 rupaye").name == "Rishi"
    assert synth.pick_voice(voices, "मेरा बिल डेढ़ सौ").name == "Lekha"
    english_only = [v for v in voices if v.locale == "en_US"]
    assert synth.pick_voice(english_only, "मेरा बिल") is None
    assert synth.pick_voice(english_only, "mera bill").name == "Alex"
    assert synth.pick_voice([], "mera bill") is None


def test_load_scenarios_needs_only_id_and_text(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text(json.dumps({"id": "a-1", "text": "hello"}) + "\n\n", encoding="utf-8")
    assert synth.load_scenarios(p) == [{"id": "a-1", "text": "hello"}]


@needs_audio
def test_generate_end_to_end(tmp_path):
    voices = synth.list_voices()
    scenarios = [{"id": "t-1", "text": "mera bill dedh sau rupaye ka hai"}]
    if synth.pick_voice(voices, scenarios[0]["text"]) is None:
        pytest.skip("no English or Hindi voice installed")
    manifest, skipped = synth.generate(scenarios, tmp_path, voices, limit=1)
    assert not skipped
    assert {r["condition"] for r in manifest} == set(degrade.CONDITIONS)
    assert all(r["source"] == "tts" and r["voice"] for r in manifest)
    for r in manifest:
        with wave.open(str(tmp_path / r["path"])) as w:
            assert (w.getframerate(), w.getnchannels()) == (16000, 1)
            assert w.getnframes() > 1000


@needs_audio
def test_cli_writes_manifest(tmp_path):
    src = tmp_path / "s.jsonl"
    src.write_text(json.dumps({"id": "t-2", "text": "paanch sau rupaye"}) + "\n", encoding="utf-8")
    if synth.pick_voice(synth.list_voices(), "paanch sau rupaye") is None:
        pytest.skip("no English or Hindi voice installed")
    out = tmp_path / "audio"
    r = subprocess.run([sys.executable, "-m", "failurepack.synth", "--scenarios", str(src),
                        "--out", str(out), "--limit", "1"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lines = (out / "audio_manifest.jsonl").read_text().splitlines()
    assert len(lines) == len(degrade.CONDITIONS)
