# Design notes

How the Hinglish failure pack is put together and why. For usage, read the [README](../README.md). For results, read the [atlas](ATLAS.md).

## Purpose

A voice agent that takes calls from Hinglish speakers is judged on a few values: how much money, which phone number, what time, which code, whether the caller said yes or no. Word error rate averages over every word and says little about whether those values survived. The pack checks the values directly.

It has three parts:

1. **Scenarios**: 150 short scripts in Roman and Devanagari Hinglish, each with the expected slot values stored.
2. **Audio tools**: a synthetic audio generator and a telephone-style degrader, so any model can be tried offline.
3. **Scorer and report**: reads hypothesis text from any speech-to-text system or agent, scores the slots, and groups what broke into named patterns.

## Principles

- **Model-agnostic.** The scorer only reads hypothesis files (`{"id", "text", "condition"?}` per line). It never calls a model.
- **Offline.** The core needs only the Python standard library. The audio tools add numpy and, on macOS, `say` and `ffmpeg`. Nothing uses the network.
- **Slot-first.** A transcript is judged on whether each stored value can be recovered from it, not on how close the words are.
- **Honest about limits.** Synthetic speech is not real speech. A run on 150 scenarios has wide confidence intervals. The pack is a probe, not a leaderboard.
- **Data in tables.** Number words, unit words and spelling variants live in `failurepack/tables.py`, so extending them does not mean editing parser logic.

## Layout

```
failurepack/
  scenarios/scenarios.jsonl   the 150 scripts
  slots.py                    normaliser and slot extractors (strict parser)
  tables.py                   number words, units, months, spelling variants
  tolerant.py                 spelling-tolerant matching of number-like words
  score.py                    scorer CLI
  report.py                   failure report CLI
  synth.py                    synthetic audio from the scripts
  degrade.py                  telephone and noise conditions
recording/                    guide and sheet for recording the scripts yourself
examples/                     sample hypothesis files, a faster-whisper runner, a comparison script
tests/                        pytest, no network
results/                      hypotheses, scores and reports from the three models in the atlas
docs/                         this file and the atlas
```

## Scenario format

One JSON object per line:

```json
{"id": "amt-007", "category": "amount", "difficulty": 2,
 "text": "mera bill dedh sau rupaye ka hai",
 "slots": [{"type": "amount", "value": "150", "unit": "INR"}],
 "notes": "dedh = 1.5; 'dedh sau' = 150"}
```

Slot types and their canonical values:

| type | canonical value | notes |
|---|---|---|
| `amount` | integer rupees as a string | hazaar, lakh, crore, sau, dedh (1.5), dhai (2.5), saadhe X, digits, Devanagari digits |
| `phone` | 10 digits | digits or digit words, "double" and "triple", +91 and leading 0 stripped |
| `time` | `HH:MM`, 24 h | saadhe, paune, sava, dedh, dhai, with subah, shaam or raat cues |
| `date`, `weekday` | `DD-MM`, weekday name | explicit dates only; no relative words such as "kal" |
| `otp`, `code` | digit or alphanumeric string | spoken letter by letter, with "double" and "triple" |
| `name` | normalised Roman form | an `aliases` list covers spelling variants |
| `confirm` | `yes` or `no` | negation is documented per scenario in `notes` |
| `correction` | the final value after the speaker corrects themself | "tees... nahi chaalis" gives 40 |

Every scenario has at least one slot. A test requires the parser to recover each stored value from the scenario's own text, so a scenario the parser cannot read is a bug in one or the other.

## Scoring

Per slot:

- **strict**: the first candidate the parser finds equals the stored value.
- **lenient**: the stored value is among the candidates.
- **silent wrong**: candidates of that slot type exist, but none equals the stored value. This is worse than missing, because a downstream system would act on it.

Per scenario: a critical failure if any slot is not strict. WER and a mixed error rate are reported alongside. The mixed error rate here is the pack's own definition (word-level edit distance after `slots.normalise`), described in the README.

Aggregates are by category, difficulty and condition. Category accuracy carries a seeded 1000-resample bootstrap 95% interval, resampling scenarios.

### Tolerant mode

ASR output spells Hindi number words in many ways. A person reads `देड सो` as "dedh sau"; the strict parser scores it as missing. So the scorer also computes a second, spelling-tolerant reading and reports both. Strict stays the primary number.

`tolerant.py` maps an unknown token onto a table word only when it is a spelling variant of exactly one of them:

1. Tokens become a phonetic skeleton (vowel length, aspirates and nukta folded).
2. Skeletons are compared with a weighted edit distance in which a wrong consonant costs more than a wrong vowel. A match needs distance at most 1.0.
3. The match must be unique. Close pairs of different numbers (saat and saath, paanch and pachas, teen and tees) are listed in `NEVER_MERGE` and refuse each other.
4. A converted word needs context: a unit word needs a number before it, a fraction word needs a number after it.

The report ends with a tolerance audit that lists every slot tolerance rescued and every slot where it turned a missing value into a wrong one. Treat the tolerant figure as an upper bound.

## Audio

`synth.py` writes 16 kHz mono wav files with macOS `say`, using a Hindi voice for Devanagari text and English-India voices for Roman text. `degrade.py` produces four conditions:

| condition | what it does |
|---|---|
| `clean` | the synthesised audio as is |
| `tel_mulaw` | G.711 mu-law at 8 kHz, the narrowband telephone codec |
| `tel_loss5` | mu-law plus 5% random frame loss |
| `noise10` | additive noise at 10 dB signal-to-noise ratio |

All randomness is seeded. A manifest records the id, path, source, voice and condition of every file.

## Decisions and trade-offs

- **Slots instead of WER.** It answers the question a builder asks, and it exposes failures that average error rates hide. The cost is a parser that has to understand Hinglish number phrases, which is the most fragile part of the pack.
- **Strict and tolerant side by side.** Spelling-exact scoring punishes models for writing a word differently. Tolerance fixes that but can read a wrong word as a number. Showing both, with an audit, keeps the trade-off visible.
- **Spelling variants added after looking at output.** The 72 variants in `tables.py` came from the first three models run. Strict numbers on those models are slightly favourable compared with an unseen model. The README says so.
- **Rule-based pattern tagging.** Failure patterns in the report come from rules over the stored slot and the hypothesis candidates. It is transparent and testable, and it misses patterns nobody wrote a rule for.
- **Synthetic audio first.** It is free, reproducible and runs offline. It is also not real speech, and Roman-script Hinglish read by an English voice sounds unnatural. The recording guide exists so real recordings can replace it.

## Known limits

- Small sample: 150 scenarios, 155 slots, so intervals are wide.
- Number parsing covers the phrases in the scenarios and the spellings in the tables, not all of Hindi.
- Names and long digit strings are scored by exact normalised match, and mostly fail for all three models. Some of that is how speech-to-text writes names and digits, and some is parser limits; the atlas separates the two where it can.
- A phone number that is not ten digits is scored as missing, so its silent-wrong rate is not a safety figure.

## Extending

- **New scenarios**: add lines to `scenarios.jsonl` with at least one slot, then run the tests. The self-consistency test tells you whether the parser can read your script.
- **New spellings**: add them to `tables.py` only when they are plainly the same word written differently. Leave out real other words and mishearings; a test checks that some common ones stay unconverted.
- **New models**: write hypothesis files and run the scorer. `examples/run_faster_whisper.py` shows one way to produce them; `examples/compare_models.py` builds a side-by-side report from several score files.
- **Real audio**: record the scripts with `recording/RECORDING_GUIDE.md`, run your model over them, and score the output the same way.
