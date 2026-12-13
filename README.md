# Hinglish failure pack

Word error rate hides the failures a voice agent is paid to avoid: a rupee amount off by a factor of ten, a phone number missing a digit, "nahi nahi, cancel mat karo" taken as a yes. This pack is a small set of Hinglish scenario scripts, each with the business-critical values stored (amounts, phone digits, times, dates, codes, names, yes/no, self-corrections), plus a scorer that checks whether those values survive a speech-to-text or agent transcript, and a report that groups what broke. It works with any model, because the scorer only reads hypothesis text files.

It is a probe, not a leaderboard.

## Quickstart

```
python3 -m venv .venv && .venv/bin/pip install -e '.[audio,dev]'
.venv/bin/python -m failurepack.score --scenarios failurepack/scenarios/scenarios.jsonl \
    --hyps examples/sample_hyps_realistic.jsonl --out scores.json
.venv/bin/python -m failurepack.report --scores scores.json --out FAILURES.md
```

Run the tests with `python -m pytest -q` (inside the venv: `.venv/bin/python -m pytest -q`).

The core (parser, scorer, report) uses only the Python standard library, Python 3.11+. `pytest` is needed only for the tests (extra `dev`); the audio tools need numpy (extra `audio`).

## Categories

| category | scenarios | what it probes |
|---|---|---|
| amount | 30 | sau / hazaar / lakh / crore, dedh / dhai / saadhe / sava / paune, digits mixed with words, rupee sign, English number words |
| phone | 20 | ten digits as words or digits, "double" / "triple", pauses between groups, +91 and leading 0 |
| time-date | 20 | saadhe / paune / sava / dedh / dhai baje, subah / shaam / raat cues, month names, numeric dates, weekdays |
| otp-code | 15 | 4 to 8 digit OTPs, PAN-like, IFSC-like and order codes spelled letter by letter |
| code-switch | 20 | English nouns in Hindi grammar and the reverse, Devanagari sentences with English words, a slot inside the switch |
| name-entity | 15 | Indian names, companies and places, with alias lists for spelling variants |
| confirm-negation | 15 | haan / nahi / "nahi nahi, cancel mat karo" and similar, each documented in `notes` |
| self-correction-bargein | 15 | "tees... nahi chaalis", fillers, false starts |

150 scenarios, difficulty 1 to 3, texts in Roman and Devanagari Hinglish. Every scenario has at least one stored slot, and the parser must recover each stored value from the scenario's own text (a test enforces this).

Scenario line: `{"id", "category", "difficulty", "text", "slots": [{"type", "value", ...}], "notes"}`. Slot types: `amount` (integer rupees), `phone` (10 digits), `time` (HH:MM, 24 h), `date` (DD-MM), `weekday`, `otp`, `code`, `name` (with `aliases`), `confirm` (yes/no), `correction` (final value after the speaker corrects themself).

## Plugging in a model

Run your speech-to-text or agent on the audio (or feed the texts to your agent), then write one JSON object per line:

```
{"id": "amt-001", "text": "mera bill ek sau rupaye ka hai"}
{"id": "amt-001", "text": "mera bill dedh sau rupaye ka hai", "condition": "tel_mulaw"}
```

`condition` is optional (default `clean`); use it to tag telephone-degraded or noisy runs. One line per (id, condition); duplicates are an error. Scenarios with no line are reported as missing and left out of the numbers.

Metrics, per slot: **strict** (the first candidate the parser finds equals the stored value), **lenient** (the value is among the candidates), **silent wrong** (candidates of that slot type exist but none equals the stored value; worse than missing). Per scenario: critical failure if any slot is not strict. Also WER and MER, aggregated by category, difficulty and condition, with a seeded 1000-resample bootstrap 95% interval on strict accuracy (resampling scenarios).

WER compares plain lower-cased tokens, so a different spelling or script counts as an error. MER here is the pack's own definition: word-level edit distance after `slots.normalise`, which maps Devanagari and spelling variants of the words in `failurepack/tables.py` (number words, rupaye, baje, months, haan / nahi and so on) to one Roman form and folds English number words onto the Hindi ones. Words outside the tables compare exactly; there is no general transliteration. It is not claimed to equal the MER of any other tool.

## Spelling variants in the strict parser

`failurepack/tables.py` lists the spellings the strict parser knows. After the first runs of three models (faster-whisper `small`, `large-v3-turbo` and a fine-tune) on the synthetic audio, I listed the spellings that tolerant mode had to repair and added the ones that are plainly the same word written differently (for example `डेड़ सौ` for "dedh sau", `हाजार`, `लेएक`, `रुपाइय`, `एप्रिल`, `डिसेंबर`; 72 variants in all). Mishearings and real other words (`सो`, `नो`, `सारे`, `साल`, `पाने`, `बारे` and so on) were deliberately left out, and the tests check that they are still not table words.

Because those spellings were chosen after looking at the output of these three models, **strict numbers on those three models are slightly favourable compared with an unseen model**. Tolerant mode (below) is the general mechanism for spellings nobody has listed yet; extend the tables when you see a new plain respelling in your own model's output.

Known effect: the strict parser can read part of a spelled-out number. If a word inside the phrase is not a table word (`बारे` in `बारे हज़ार पाँच सौ`, "twelve thousand five hundred"), the parser reads the part it knows (`हज़ार पाँच सौ` = 1500) and reports that, a silent wrong value. The silent-wrong rate in strict mode is therefore an upper bound on what a person would call a wrong number heard.

## Spelling-tolerant mode

Speech-to-text often writes Hindi number words in spellings the parser does not know (`देड सो` for "dedh sau", `पाचस हाजार` for "pachas hazaar"). A person reads these correctly; the strict parser scores them as missing. So the scorer computes a second reading of every hypothesis and reports both. The strict fields are exactly as before; the new ones are `tolerant_acc` (strict-style accuracy under tolerance), `tolerant_lenient_acc`, `tolerant_silent_wrong_rate`, `tolerant_critical_fail_rate`, and per slot `tolerant_status`, `tolerant_candidates`. `--no-tolerant` skips it. `FAILURES.md` shows both columns and ends with a **tolerance audit**: every slot tolerance rescued (with the heard word → table word pairs), every slot where it turned a missing value into a wrong one, and any slot that was strict before and is not now.

Rules (`failurepack/tolerant.py`):

- A token that is not already in `tables.py` is mapped to a table word only if it is a close phonetic variant of exactly one. Both scripts are reduced to a phonetic skeleton (vowel length and diphthongs folded, aspirates folded, nukta and chandrabindu folded, z/j folded, final schwa dropped, doubled vowels collapsed; doubled consonants are kept).
- Skeletons are compared with a weighted edit distance: a vowel edit costs 0.25, a soft consonant edit (c/j, k/g, p/b, m/n, d/r, dropping n, m or h) 0.5, any other consonant edit 1.25. The limit is 1.0, so a wrong consonant is never tolerated on its own, and skeletons of two or fewer symbols must match exactly.
- The match must be unique: the next-closest word with a different value must be clearly further away, and pairs in `NEVER_MERGE` (saat/saath, paanch/pachas, char/chaalis, teen/tees, nau/nabbe) refuse each other. A test checks that no table word resolves to a different table word and that every identical-skeleton pair is listed.
- Scope: number words, hazaar/lakh/crore/sau, dedh/dhai/saadhe/sava/paune, rupaye, baje/bajkar, month and weekday names. Number-like words are only converted next to an anchor (a digit, a number, unit, fraction or currency word, or a word just converted). Safety gates: tolerance never invents a value from a lone unit or fraction word. A converted unit word (sau, hazaar, lakh, crore) needs a digit, number word, fraction word or just-converted word before it (so `सो` next to "rupaye" stays untouched), and a converted fraction word (dedh, dhai, saadhe, sava, paune) needs a digit, number, unit or clock word after it (so the verb `बान` is not "paune"). The one exception is a fraction + unit pair of two unknown words (`देड सो`), which vouch for each other when each resolves uniquely and the pair touches an anchor. Consequently some mis-spellings stay unrecovered on purpose, for example `पाज` (as close to "baje" as to "paanch") followed by `सो`. Digits, names, yes/no words, correction markers, spelled letters and a list of common function words (ka, ki, mein, din, log, for, so ...) are never touched.

Limits, stated plainly: **the tolerant figure is an upper bound that trades strictness for readability; strict is still the primary number.** The phonetic rules are hand-made, not learned. They will sometimes read a wrong word as a number (the audit lists those cases) and sometimes refuse a word a person would read, for example `पच्च`, which is as close to "pachchis" (25) as to "pachas" (50), or `तुलक पोजित हजार`, a mis-hearing of "2 lakh 50 hazaar", which stays wrong on purpose. The function-word list is short; an unlisted ordinary word that sounds like a number word and stands next to a number can be converted.

## Audio and recording

The audio tools are optional; the scorer never touches audio.

```
.venv/bin/python -m failurepack.synth --scenarios failurepack/scenarios/scenarios.jsonl --out audio --limit 20
```

`failurepack/synth.py` renders the scripts with the macOS `say` voices and writes `audio/<condition>/<id>.wav` for four conditions, plus `audio_manifest.jsonl` (id, path, source `tts`, voice, condition). The conditions come from `failurepack/degrade.py`: `clean`, `tel_mulaw` (G.711 mu-law at 8 kHz), `tel_loss5` (5% random frame loss) and `noise10` (additive noise at 10 dB SNR), all seeded. With the default Mac voices, Lekha (hi_IN) reads Devanagari text and the English-India voices (Aman, Rishi, Tara) read Roman text. Run each model over the wavs yourself and write the transcripts in the hypothesis format above, with the manifest's condition in the `condition` field.

Caveats: this is text-to-speech, not real speech. Roman-script Hinglish read by an English voice has an unnatural accent, so treat results on it as a rough stress test, not as a measure of real callers.

`recording/` is the kit for recording the scripts in your own voice instead: `RECORDING_GUIDE.md` explains how, and `make_record_sheet.py` generates the CSV of ids, texts and target filenames.

## Examples

`examples/sample_hyps_perfect.jsonl` repeats every reference text, so it should score 100% strict; it checks the plumbing and says nothing about any model. `examples/sample_hyps_realistic.jsonl` is **made up**: hand-written, plausible mistakes on top of lower-cased reference text, not the output of any model. Any accuracy figure it produces describes the made-up mistakes, not a real system. See `examples/README.md`. Regenerate both with `python examples/make_examples.py`.

## Limits

- Synthetic text-to-speech audio is not real speech. Results on it say little about real callers, accents or phones.
- A single run has no run-to-run variance, and the bootstrap interval only reflects which scenarios were drawn. At 15 to 30 scenarios per category the intervals are wide; do not rank models on a few points.
- The scorer judges text, through a rule-based parser. The parser is deterministic and tested, but limited:
  - amounts need a currency word or sign or a scale word (sau, hazaar, lakh, crore) to count; a bare "paanch" or "5000" is not an amount. Handled written forms: `5,000`, `1,50,000`, `₹5,000`, `Rs. 5000`, `5000/-`, `2.5 lakh`. Not handled: `5.000` (a dot followed by exactly three digits could mean 5 or 5000, so it is refused), shorthand such as `5k`;
  - phone and OTP digits are read from runs of digit words and digits. Digits separated by spaces, commas, hyphens or dots join into one run (`9, 8, 7, ...`, `98765 43210`, `9876-543-210`, `9.8.7.6...`), and a Devanagari or Roman digit word in `tables.py` (for example the "शूने" spelling of zero) joins the digits next to it. A leading `+91` / `91` / `0091` / `910` / `0` is stripped only when exactly 10 digits remain; any other length gives no phone candidate (the report still diagnoses it as a drop or insertion). A stray "do" ("kar do") next to the digits can break or lengthen the run, and a digit word that is not in the tables is not recognised;
  - times need "baje", "bajkar", `H:MM`, `H.MM` followed by baje / am / pm, or the saadhe / paune / sava forms; a bare `5.30` is not a time; "eight thirty" in English is not parsed; the am/pm cue is the nearest subah / dopahar / shaam / raat word;
  - dates need a day and a month name, `DD/MM`, `DD-MM[-YYYY]` or `DD.MM.YYYY`; a bare `15.12` is not a date (it is a decimal); "paanch tareekh" alone is not enough;
  - names are found through a built-in list of about 50 names, companies and places, plus the per-scenario alias list; unseen names are only recognised through aliases;
  - confirm uses the first yes/no word after the last correction marker; "haan" followed by a clarification and the many ways of saying yes without a keyword are not handled;
  - self-correction is detected as a marker (nahi, matlab, sorry, no wait, ruko...) between two numbers.
- Failure-pattern tags in the report are rule-based guesses from the candidates found, not diagnoses.
- Scenarios were written by one person and are not a sample of any real call traffic.

## Layout

```
failurepack/scenarios/scenarios.jsonl   the scripts
failurepack/slots.py, tables.py         normaliser, extractors, rule tables (edit the tables to extend)
failurepack/tolerant.py                 spelling-tolerant matching of number-like words
failurepack/score.py, report.py         scorer CLI, FAILURES.md generator
failurepack/synth.py, degrade.py        TTS audio generator and telephone-style degradation
recording/                              own-voice recording kit (guide, record sheet generator)
examples/                               sample hypotheses, faster-whisper runner, model comparison script
results/                                three-model scores, reports, hypotheses, COMPARISON.md
docs/                                   ATLAS.md
tests/                                  pytest, no network
```

## Results on three models

Scope, stated plainly: the audio is synthetic text-to-speech, each model was run once per condition, the pack has 150 scenarios and 155 stored slots, and the intervals are wide. Differences of a few points between models can be noise, and real callers, accents and phone lines may behave differently.

Slot accuracy on clean audio (copied from `results/COMPARISON.md`):

| model | strict | tolerant |
|---|---|---|
| small (faster-whisper small) | 30.3% | 37.4% |
| turbo (faster-whisper large-v3-turbo) | 42.6% | 50.3% |
| lora (Hinglish LoRA fine-tune, whisper-small, int8) | 40.0% | 43.9% |

- [`results/COMPARISON.md`](results/COMPARISON.md): full comparison, all four conditions, by category, significance tests
- [`results/reports/`](results/reports/): per-model failure reports
- [`results/scores/`](results/scores/): score JSON files
- [`results/hyps/`](results/hyps/): hypothesis files
- [`docs/ATLAS.md`](docs/ATLAS.md): atlas of the failure patterns

These numbers are a probe, not a leaderboard.
They show which kinds of values break, not which model is better.
Do not rank models on them.

## Running a local model

`examples/run_faster_whisper.py` transcribes the synthetic audio with faster-whisper, and `examples/compare_models.py` turns several score files into one comparison report. Usage, options and file naming are in [`examples/README.md`](examples/README.md). Virtualenvs (`.venv/`, `.venv-asr/`) and `.claude/` are local only and not part of the repository.

## License

Apache-2.0. See `LICENSE`.
