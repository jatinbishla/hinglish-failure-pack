# Recording the scripts yourself

Real speech is the point of this pack. Synthetic audio from `failurepack.synth` is a stand-in, not a replacement.

## Setup
- A phone voice memo app is fine. Hold the phone about 20 cm from your mouth.
- Quiet room, no fan or AC running. Soft furnishings help.
- Speak at your normal pace, the way you would on a call. Do not over-enunciate.

## Procedure
1. Generate the sheet: `python recording/make_record_sheet.py` (writes `recording/record_sheet.csv` with columns `id, text, target_filename`).
2. Read each `text` once, naturally. Where the text contains a self-correction, filler or hesitation, say it as written.
3. If you fumble, re-record the whole line. Do not splice.
4. Record in batches of 10 to 20 lines, one memo per batch, or one memo per line.

## File naming and format
- Final files are named `{id}.wav` (the `target_filename` column), for example `amt-007.wav`.
- Convert each recording to 16 kHz mono 16-bit wav:

```
ffmpeg -i memo.m4a -ar 16000 -ac 1 -c:a pcm_s16le amt-007.wav
```

- To split one long memo by hand, use `ffmpeg -ss START -to END -i memo.m4a ...` per line.

## Degraded versions
Run `failurepack.degrade.degrade(src, dst, condition)` on each wav for `tel_mulaw`, `tel_loss5`, `noise10`.

## Notes
- Record only the scripted text. Do not record real calls, real customers or anyone else's voice.
- Label these files as human recordings in your own manifest (`source: "human"`), separate from the TTS ones (`source: "tts"`).
- One speaker is one accent and one voice. State that when reporting results.
