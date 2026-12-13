# Contributing

- Run the tests with `python -m pytest -q`. They need no network.
- Adding scenarios: read `SPEC.md` for the scenario format and rules, then add lines to `failurepack/scenarios/scenarios.jsonl`. Every scenario needs at least one stored slot, and the parser must recover each stored value from the scenario's own text (a test enforces this).
- New number-word spellings go in `failurepack/tables.py`, with a test. Add only spellings that are plainly the same word written differently; mishearings and real other words stay out.
- Keep results honest: say what was run, how many times, and on what audio.
