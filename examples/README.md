# Example hypothesis files

JSON lines have no comments, so the labels live here.

- `sample_hyps_perfect.jsonl`: the hypothesis text is the reference text of every scenario. Scoring it should give 100% strict slot accuracy. It checks the scorer, not any model.
- `sample_hyps_realistic.jsonl`: **made up.** It is not the output of any speech model. Most lines are the reference text lower-cased. About sixty lines carry hand-written mistakes of the kinds speech-to-text tends to make on Hinglish: a dropped or merged digit, "dedh sau" heard as "ek sau", "nahi nahi" heard as "haan", a self-correction ignored, a misspelt name, a slot cut out of a code-switched sentence. A few scenarios appear twice, once correct under `clean` and once mistaken under `tel_mulaw`, so the by-condition table has something to show.

Both files are produced by `python examples/make_examples.py`, which reads `failurepack/scenarios/scenarios.jsonl`. Edit the `MISTAKES` table in that script to change the realistic file.

Line format: `{"id": "amt-001", "text": "...", "condition": "clean"}`; `condition` is optional.

## Running a local model

`run_faster_whisper.py` transcribes the audio written by `failurepack.synth` with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). It is standalone (standard library, `numpy` and `faster_whisper`; no `failurepack` import), so run it with whichever interpreter has faster-whisper installed. Each wav is read with the `wave` module and passed to the model as a float32 array, so PyAV is never used; wavs must be 16 kHz mono PCM16 (what `synth` writes), and any other format is skipped with a warning rather than resampled. It makes no network calls itself, but `faster_whisper` downloads a model by name on first use; pass a local snapshot directory to avoid that.

```
python examples/run_faster_whisper.py --audio-dir audio --model small --out-dir hyps
python examples/run_faster_whisper.py --audio-dir audio --model large-v3-turbo --out-dir hyps
```

Options: `--language hi|en|auto` (default `auto`: the model detects the language, nothing is forced), `--conditions clean,tel_mulaw,tel_loss5,noise10`, `--limit N` (files per condition), `--device cpu`, `--compute-type int8`, `--beam-size 5`. Decoding uses temperature 0, no VAD filter and no conditioning on previous text.

For each condition it writes `hyps_<model>_<condition>.jsonl` (`{"id", "text"}` only) and `lang_<model>_<condition>.jsonl` (`{"id", "language", "prob"}`, the detected language, for counting language-ID errors). A killed run can be restarted with the same command: ids already in a hyps file are skipped. At the end it prints the file count, wall time and a real-time factor (transcription time divided by audio duration, from the wav headers).

Score each condition separately:

```
.venv/bin/python -m failurepack.score --scenarios failurepack/scenarios/scenarios.jsonl \
    --hyps hyps/hyps_small_clean.jsonl --out scores_small_clean.json
```

The hyps files carry no `condition` field, so each file is scored as `clean`; the condition lives in the file name. Treat the numbers as a probe on synthetic audio, from a single run.

## Comparing several models

`compare_models.py` (standard library only) reads the score files written by `failurepack.score`, named `<key>_<condition>.json`, and writes one Markdown report: headline table with confidence intervals, by-category table, change from clean under degraded audio, interval overlap and paired per-slot sign tests, a spotlight of clean slots where models gave the same wrong value or disagreed, and the categories and slot types that every model fails. Descriptions after `=` may contain commas.

```
python examples/compare_models.py --scores-dir runs/scores \
    --models "small=faster-whisper small,turbo=faster-whisper large-v3-turbo,lora=Hinglish LoRA fine-tune (whisper-small, int8)" \
    --conditions clean,tel_mulaw,tel_loss5,noise10 --out runs/COMPARISON.md
```

Missing score files are listed at the end of the report and skipped. Like the scores it reads, the report comes from one run on synthetic audio.
