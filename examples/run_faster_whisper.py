#!/usr/bin/env python3
"""Transcribe the pack's audio with faster-whisper and write hypothesis files.

Standalone on purpose: it needs only the standard library and faster_whisper,
so it can run in a different interpreter from the one that runs the pack.

For every condition it writes
  OUT_DIR/hyps_<model-label>_<condition>.jsonl   {"id", "text"}
  OUT_DIR/lang_<model-label>_<condition>.jsonl   {"id", "language", "prob"}
Re-running skips ids already present in the hyps file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import wave
from pathlib import Path

DEFAULT_CONDITIONS = "clean,tel_mulaw,tel_loss5,noise10"
PROGRESS_EVERY = 25


def model_label(model: str) -> str:
    """Filesystem-safe label: the model name, or the basename of a local path."""
    p = Path(model.rstrip("/\\"))
    name = p.name
    # HF cache snapshot dirs end in a commit hash; use the repo name instead.
    for part in p.parts:
        if part.startswith("models--"):
            if re.fullmatch(r"[0-9a-f]{20,}", name):
                name = part[len("models--"):].replace("--", "_")
            break
    label = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return label or "model"


def read_manifest(audio_dir: Path) -> list[dict]:
    path = audio_dir / "audio_manifest.jsonl"
    if not path.is_file():
        sys.exit(f"error: {path} not found")
    rows = []
    with path.open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                sys.exit(f"error: {path}:{n}: bad JSON ({e})")
            for key in ("id", "path", "condition"):
                if key not in row:
                    sys.exit(f"error: {path}:{n}: missing '{key}'")
            rows.append(row)
    return rows


def done_ids(path: Path) -> set[str]:
    """Ids already in a hyps file; a truncated last line is ignored."""
    ids: set[str] = set()
    if not path.is_file():
        return ids
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                ids.add(json.loads(line)["id"])
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
    return ids


def open_append(path: Path):
    """Open for appending; start on a fresh line if the file lacks a final newline."""
    needs_newline = False
    if path.is_file() and path.stat().st_size > 0:
        with path.open("rb") as f:
            f.seek(-1, 2)
            needs_newline = f.read(1) != b"\n"
    fh = path.open("a", encoding="utf-8")
    if needs_newline:
        fh.write("\n")
    return fh


def load_wav(path: Path, np):
    """Read a 16 kHz mono PCM16 wav as float32 in [-1, 1); return (array, seconds).

    Raises ValueError for any other format (no resampling is attempted).
    The array is passed to faster-whisper directly, so PyAV is never used.
    """
    try:
        with wave.open(str(path), "rb") as w:
            channels, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
            if (channels, width, rate) != (1, 2, 16000):
                raise ValueError(f"expected 16 kHz mono PCM16, got {rate} Hz, "
                                 f"{channels} ch, {width * 8}-bit")
            frames = w.readframes(w.getnframes())
    except (wave.Error, EOFError, OSError) as e:
        raise ValueError(f"cannot read wav: {e}") from e
    audio = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    return audio, len(audio) / 16000.0


def write_line(fh, obj: dict) -> None:
    fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
    fh.flush()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--audio-dir", required=True, type=Path)
    ap.add_argument("--model", required=True, help="faster-whisper model name or local path")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--language", default="auto", help="hi, en, or auto (detect; default)")
    ap.add_argument("--conditions", default=DEFAULT_CONDITIONS)
    ap.add_argument("--limit", type=int, default=None, help="max files per condition")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--compute-type", default="int8")
    ap.add_argument("--beam-size", type=int, default=5)
    args = ap.parse_args()

    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    language = None if args.language == "auto" else args.language
    label = model_label(args.model)

    manifest = read_manifest(args.audio_dir)
    by_cond: dict[str, list[dict]] = {c: [] for c in conditions}
    for row in manifest:
        if row["condition"] in by_cond:
            by_cond[row["condition"]].append(row)
    for c in conditions:
        if not by_cond[c]:
            print(f"warning: no manifest rows for condition '{c}'", file=sys.stderr)
        if args.limit is not None:
            by_cond[c] = by_cond[c][: args.limit]

    args.out_dir.mkdir(parents=True, exist_ok=True)

    import numpy as np  # imported late, like faster_whisper
    from faster_whisper import WhisperModel  # imported late so --help works without it

    t_start = time.time()
    print(f"loading model '{args.model}' (label {label}) on {args.device}/{args.compute_type}",
          file=sys.stderr)
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    print(f"model loaded in {time.time() - t_start:.1f}s", file=sys.stderr)

    n_done = 0          # files transcribed in this run
    n_skipped = 0       # files skipped because already present
    n_missing = 0       # manifest rows whose wav is absent
    audio_secs = 0.0    # audio duration transcribed in this run
    n_bad = 0           # wavs skipped because they are not 16 kHz mono PCM16
    t_loop = time.time()

    for cond in conditions:
        hyps_path = args.out_dir / f"hyps_{label}_{cond}.jsonl"
        lang_path = args.out_dir / f"lang_{label}_{cond}.jsonl"
        seen = done_ids(hyps_path)
        rows = by_cond[cond]
        todo = [r for r in rows if r["id"] not in seen]
        n_skipped += len(rows) - len(todo)
        print(f"[{cond}] {len(rows)} files, {len(rows) - len(todo)} already done, "
              f"{len(todo)} to do", file=sys.stderr)

        with open_append(hyps_path) as hf, open_append(lang_path) as lf:
            for row in todo:
                wav = args.audio_dir / row["path"]
                if not wav.is_file():
                    print(f"warning: missing {wav}", file=sys.stderr)
                    n_missing += 1
                    continue
                try:
                    audio, dur = load_wav(wav, np)
                except ValueError as e:
                    print(f"warning: skipping {wav}: {e}", file=sys.stderr)
                    n_bad += 1
                    continue
                segments, info = model.transcribe(
                    audio,
                    language=language,
                    beam_size=args.beam_size,
                    temperature=0.0,
                    vad_filter=False,
                    condition_on_previous_text=False,
                )
                text = " ".join(s.text.strip() for s in segments).strip()
                write_line(hf, {"id": row["id"], "text": text})
                write_line(lf, {"id": row["id"], "language": info.language,
                                "prob": round(float(info.language_probability), 4)})
                n_done += 1
                audio_secs += dur
                if n_done % PROGRESS_EVERY == 0:
                    print(f"  {n_done} files, {time.time() - t_loop:.0f}s elapsed "
                          f"(now in {cond})", file=sys.stderr)

    wall = time.time() - t_start
    loop = time.time() - t_loop
    print("---", file=sys.stderr)
    print(f"model: {args.model} (label {label})")
    print(f"files transcribed: {n_done} (skipped as already done: {n_skipped}, "
          f"missing wav: {n_missing}, unsupported wav: {n_bad})")
    print(f"total wall time: {wall:.1f}s (transcription loop {loop:.1f}s)")
    if n_done and audio_secs > 0:
        print(f"audio transcribed: {audio_secs:.1f}s; real-time factor "
              f"{loop / audio_secs:.3f} (loop time / audio time, lower is faster)")


if __name__ == "__main__":
    main()
