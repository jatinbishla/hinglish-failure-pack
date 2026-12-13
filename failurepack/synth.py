"""Offline synthetic audio for the scenarios: macOS `say` + ffmpeg.

All audio produced here is text-to-speech (`source: "tts"`), not real speech.
Only the `id` and `text` fields of each scenario are used.

    python -m failurepack.synth --limit 5 --out /tmp/fp-audio-test
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from failurepack import degrade

DEFAULT_SCENARIOS = Path(__file__).parent / "scenarios" / "scenarios.jsonl"
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
VOICE_LINE = re.compile(r"^(?P<name>.+?)\s+(?P<locale>[a-z]{2,3}_[A-Za-z]{2})\s+#")


@dataclass(frozen=True)
class Voice:
    name: str
    locale: str


def parse_voices(listing: str) -> list[Voice]:
    """Parse the output of `say -v '?'`."""
    voices = []
    for line in listing.splitlines():
        m = VOICE_LINE.match(line.strip())
        if m:
            voices.append(Voice(m["name"].strip(), m["locale"]))
    return voices


def list_voices() -> list[Voice]:
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True)
    return parse_voices(out.stdout)


def pick_voice(voices: list[Voice], text: str) -> Voice | None:
    """Best voice for `text`, or None when nothing suitable is installed.

    Devanagari needs a Hindi voice (None otherwise, never a guess).
    Roman Hinglish prefers en_IN, then hi_IN, then any English voice.
    """
    hindi = [v for v in voices if v.locale.startswith("hi_")]
    indian_english = [v for v in voices if v.locale == "en_IN"]
    english = [v for v in voices if v.locale.startswith("en_")]
    if DEVANAGARI.search(text):
        return hindi[0] if hindi else None
    for group in (indian_english, hindi, english):
        if group:
            return group[0]
    return None


def load_scenarios(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            rows.append({"id": row["id"], "text": row["text"]})
    return rows


def say_to_wav(text: str, voice: Voice, dst: Path) -> None:
    """Synthesise with `say`, convert to 16 kHz mono 16-bit wav with ffmpeg."""
    with tempfile.TemporaryDirectory() as tmp:
        aiff = Path(tmp) / "raw.aiff"
        subprocess.run(["say", "-v", voice.name, "-o", str(aiff), "--", text], check=True)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff),
             "-ar", str(degrade.SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dst)],
            check=True,
        )


def generate(scenarios: list[dict], out: Path, voices: list[Voice], limit: int | None = None,
             seed: int = 0) -> tuple[list[dict], list[dict]]:
    """Write clean + degraded wavs; return (manifest rows, skipped scenarios)."""
    manifest: list[dict] = []
    skipped: list[dict] = []
    done = 0
    for sc in scenarios:
        if limit is not None and done >= limit:
            break
        voice = pick_voice(voices, sc["text"])
        if voice is None:
            skipped.append({"id": sc["id"], "reason": "no suitable voice installed"})
            continue
        paths = {c: out / c / f"{sc['id']}.wav" for c in degrade.CONDITIONS}
        for p in paths.values():
            p.parent.mkdir(parents=True, exist_ok=True)
        say_to_wav(sc["text"], voice, paths["clean"])
        for cond in degrade.DEGRADED:
            degrade.degrade(paths["clean"], paths[cond], cond, seed=seed + done)
        for cond, p in paths.items():
            manifest.append({"id": sc["id"], "path": str(p.relative_to(out)), "source": "tts",
                             "voice": voice.name, "voice_locale": voice.locale, "condition": cond})
        done += 1
    return manifest, skipped


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    ap.add_argument("--out", type=Path, default=Path("audio"))
    ap.add_argument("--limit", type=int, default=None, help="synthesise only the first N scenarios")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    if shutil.which("say") is None or not degrade.have_ffmpeg():
        print("error: needs macOS `say` and ffmpeg on PATH; no audio written", file=sys.stderr)
        return 1
    voices = list_voices()
    print("voices available for use:", ", ".join(f"{v.name} ({v.locale})" for v in voices
          if v.locale.startswith(("hi_", "en_IN"))) or "none of hi_IN / en_IN")
    if not any(v.locale.startswith("hi_") for v in voices):
        print("warning: no Hindi voice installed; Devanagari scenarios will be skipped "
              "and Roman text is read by an English voice (accent is not Hindi).", file=sys.stderr)

    args.out.mkdir(parents=True, exist_ok=True)
    manifest, skipped = generate(load_scenarios(args.scenarios), args.out, voices,
                                 args.limit, args.seed)
    with (args.out / "audio_manifest.jsonl").open("w", encoding="utf-8") as f:
        for row in manifest:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"wrote {len(manifest)} files for {len(manifest) // len(degrade.CONDITIONS)} scenarios "
          f"to {args.out}; skipped {len(skipped)}")
    for s in skipped:
        print(f"  skipped {s['id']}: {s['reason']}", file=sys.stderr)
    return 0 if manifest else 1


if __name__ == "__main__":
    raise SystemExit(main())
