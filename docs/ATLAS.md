# Where Hinglish voice agents break: a slot-level failure atlas

Jatin Bishla · 2026-12-13

## Summary

- Three speech-to-text setups were run on 150 Hinglish scenarios with 155 stored slots (amounts, phone digits, times, dates, codes, names, yes/no, self-corrections). The audio is synthetic text-to-speech, one run per model per condition.
- Clean audio, strict / tolerant slot accuracy: `small` 30.3% / 37.4%, `large-v3-turbo` 42.6% / 50.3%, `fine-tune` 40.0% / 43.9%. The 95% intervals are wide (for example 34.9 to 49.7 for `large-v3-turbo`).
- Finding 1: a wrong value is common, not only a missing one. Silent-wrong (a value of the right type, but not the stored one) is 11.0%, 19.4% and 20.6% of slots on clean audio, in the same model order: about one slot in five for the two larger models.
- Finding 2: phone numbers (25.0%, 15.0%, 10.0% strict), names (13.3%, 20.0%, 6.7%) and slots inside code-switched sentences (19.0%, 19.0%, 23.8%) are among the weakest groups.
- Finding 3: yes/no with negation holds up (73.3%, 86.7%, 93.3% strict, 0.0% silent wrong for all three).
- `large-v3-turbo` and `fine-tune` are not distinguishable in the paired test. This is a probe on synthetic audio, not a ranking.

## What a slot is, and why not WER

A voice agent acts on a few values: an amount, a phone number, a time. A transcript can be far from the reference text and still carry the right value, or be close and carry the wrong one. Mean WER on clean audio is 96.2% for `small`, 89.2% for `large-v3-turbo` and 90.1% for `fine-tune`. WER compares plain lower-cased tokens, so a different spelling or script counts as an error, and a WER this high does not tell you whether the value survived.

The pack stores the expected value of every slot and checks whether a rule-based parser finds it in the transcript.

- **Strict:** a slot is right only when the first value the parser finds equals the stored value.
- **Tolerant:** the same check after phonetic spelling variants of Hindi number words are mapped to words the parser knows; it is an upper bound, and strict stays the primary number.
- **Silent wrong:** the parser finds a value of the right type, but not the stored one; this is worse than a missing value.

The parser stands in for an agent's value extraction. An agent with a different extraction step would read some of these transcripts differently.

## Results at a glance

Models: `small` is faster-whisper small (int8, CPU). `large-v3-turbo` is faster-whisper large-v3-turbo. `fine-tune` is a LoRA-tuned whisper-small for Hinglish, served as an int8 build. The runner's documented defaults are language auto-detect, temperature 0, no VAD filter and no conditioning on previous text. The files in `results/` do not record the flags of each run.

| model | condition | strict acc (95% CI) | tolerant acc (95% CI) | silent wrong, strict → tolerant |
|---|---|---|---|---|
| small | clean | 30.3% [22.9, 37.3] | 37.4% [28.9, 44.8] | 11.0% → 11.6% |
| small | tel_mulaw | 23.2% [16.7, 30.3] | 29.0% [22.2, 36.6] | 14.8% → 15.5% |
| small | tel_loss5 | 23.2% [16.8, 29.6] | 31.6% [24.3, 39.4] | 16.1% → 14.8% |
| small | noise10 | 11.6% [7.1, 16.6] | 14.8% [9.6, 20.3] | 5.8% → 8.4% |
| large-v3-turbo | clean | 42.6% [34.9, 49.7] | 50.3% [41.8, 57.7] | 19.4% → 16.8% |
| large-v3-turbo | tel_mulaw | 42.6% [34.8, 50.3] | 46.5% [38.8, 53.9] | 20.0% → 18.7% |
| large-v3-turbo | tel_loss5 | 37.4% [29.7, 45.1] | 40.6% [33.1, 48.4] | 19.4% → 17.4% |
| large-v3-turbo | noise10 | 34.2% [27.1, 41.5] | 37.4% [30.3, 44.5] | 15.5% → 16.1% |
| fine-tune | clean | 40.0% [31.8, 47.7] | 43.9% [35.7, 51.6] | 20.6% → 20.0% |
| fine-tune | tel_mulaw | 38.7% [31.0, 46.8] | 41.3% [33.8, 49.0] | 20.0% → 20.0% |
| fine-tune | tel_loss5 | 39.4% [31.6, 47.1] | 43.2% [35.1, 51.0] | 18.7% → 18.1% |
| fine-tune | noise10 | 34.8% [26.5, 42.6] | 36.8% [28.9, 44.4] | 18.7% → 18.1% |

By category, clean audio (strict / tolerant):

| category | slots | small | large-v3-turbo | fine-tune |
|---|---|---|---|---|
| amount | 30 | 30.0% / 43.3% | 40.0% / 60.0% | 46.7% / 56.7% |
| code-switch | 21 | 19.0% / 23.8% | 19.0% / 28.6% | 23.8% / 28.6% |
| confirm-negation | 15 | 73.3% / 73.3% | 86.7% / 86.7% | 93.3% / 93.3% |
| name-entity | 15 | 13.3% / 13.3% | 20.0% / 20.0% | 6.7% / 6.7% |
| otp-code | 15 | 26.7% / 33.3% | 46.7% / 46.7% | 13.3% / 13.3% |
| phone | 20 | 25.0% / 25.0% | 15.0% / 15.0% | 10.0% / 15.0% |
| self-correction-bargein | 15 | 26.7% / 40.0% | 53.3% / 66.7% | 66.7% / 66.7% |
| time-date | 24 | 33.3% / 45.8% | 66.7% / 75.0% | 58.3% / 62.5% |

On clean audio, all three pairs of confidence intervals overlap. The paired per-slot sign test finds `small` vs `large-v3-turbo` (12 vs 31 slots won, p = 0.0054) and `small` vs `fine-tune` (18 vs 33, p = 0.0489) unlikely to be chance alone, with no correction for multiple tests. `large-v3-turbo` vs `fine-tune` is not distinguishable (22 vs 18, p = 0.6358), and at noise10 it is 20 vs 21, p = 1.0000, so no winner is claimed between them.

## The atlas

Examples are copied from the score files, and models appear in the order `small`, `large-v3-turbo`, `fine-tune`. "How often" counts clean-audio slots with a rule-based tag from the failure reports. The tags are guesses from the parser's candidates, not diagnoses. Each failed slot gets one tag, across all slot types. "What would help" lines are suggestions and were not tested.

### 1. An amount is read from part of the phrase

**What happens.** When one word of a spelled-out amount is unknown to the parser, it reads the part it knows. The result is a smaller number that looks valid. Sometimes the model itself writes a wrong figure.

**Example.** `amt-010`, reference `मुझे बारह हज़ार पाँच सौ रुपये वापस चाहिए`, stored value `12500`. `amt-021`, reference `ek crore pachas lakh ka project hai`, stored value `15000000`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| amt-010 | small | मुजी बारे हाजार पाज सो रुपे वापस चाहिए | `1000`, wrong |
| amt-010 | large-v3-turbo | मुझे 12,500 रुपए वापस चाहिए. | `12500`, exact |
| amt-010 | fine-tune | मुझे बारे हज़ार पाँच सौ रुपये वापस चाहिए | `1500`, wrong |
| amt-021 | small | अग्क्रोर पच्छास लेग का प्रजेक्त है | nothing, missing |
| amt-021 | large-v3-turbo | एक क्रोर पैचास लेख का प्रजेक्ट है, | `10000000`, wrong |
| amt-021 | fine-tune | एक क्रोर पैचास लेख का प्रजेक्ट है | `10000000`, wrong |

**How often.** `amount_wrong_value`: 3 / 7 / 8. `amount_scale_error`: 0 / 1 / 0. The amount category's silent-wrong rate (strict, clean) is 10.0% / 30.0% / 26.7%. The tag covers every amount that is present but different, not only partial-phrase reads.

**Why it matters.** In `amt-021`, "one crore fifty lakh" becomes one crore, and nothing in the output marks it as doubtful. An agent that confirms or charges on that value does so confidently.

**What would help (suggestion).** Read every amount back in words and digits and require an explicit yes before acting.

### 2. Number words in spellings the parser has no entry for

**What happens.** The transcript carries a word a person reads correctly, but in a spelling or script the strict parser does not list. Strict scores it as missing. Tolerant mode recovers some of these.

**Example.** `amt-001`, reference `mera bill dedh sau rupaye ka hai`, stored value `150`.

| model | hypothesis | strict | tolerant |
|---|---|---|---|
| small | मेरा बिल देड सो रुपाये का है | missing | exact |
| large-v3-turbo | मेरा बिल डेड़ सो रुपाये का है. | missing | exact |
| fine-tune | मेरा बिल डेड़ सौ रुपाइय का है | exact | exact |

Output script also varies. For `amt-017` (`ek lakh paintalis hazaar rupaye salary hai meri`), `small` wrote `ایक لیکھ 45 ہزار روپائے سیلیری ہے مری` in Urdu script, and the parser found nothing.

**How often.** `amount_missing`: 21 / 10 / 8. Slots rescued by tolerant mode, all slot types: 11 / 12 / 6. In the amount category, strict to tolerant goes 30.0% to 43.3%, 40.0% to 60.0% and 46.7% to 56.7%. The tag cannot separate "misheard" from "misspelt".

**Why it matters.** A model that writes the right words in a form downstream code does not read fails like one that misheard. Devanagari, Roman and Urdu script all appear.

**What would help (suggestion).** Normalise number words with a table of observed spellings and phonetic matching behind it. The runner's `--language` option defaults to `auto`; whether fixing the language reduces script drift was not tested.

### 3. Fraction words: dedh, dhai, saadhe, sava, paune

**What happens.** The fraction word is lost or replaced, so "two and a half hundred" becomes 200 or 100, and "half past five" becomes five o'clock.

**Example.** `amt-003`, reference `मेरा बिल ढाई सौ रुपये का आया है`, stored value `250`. `td-002`, reference `subah saadhe paanch baje uthna hai`, stored value `05:30`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| amt-003 | small | मेरा बिल भाई सो रुपे का आया है | nothing, missing |
| amt-003 | large-v3-turbo | मेरा बिल्द 200 रुपे का आया है. | `200`, wrong |
| amt-003 | fine-tune | मेरा बिल्भाई सौ रुपये का आया है | `100`, wrong |
| td-002 | small | सुब सारे पाच भजे उठना है | nothing, missing |
| td-002 | large-v3-turbo | सुबह सारे पांच बजे उठना है | `05:00`, wrong |
| td-002 | fine-tune | सुबह साढ़े पांच बजे उठना है | `05:30`, exact |

**How often.** `fraction_word_misread`: 1 / 2 / 3. `time_half_hour_error`: 1 / 2 / 0. Unreadable fraction words land under `amount_missing` or `time_missing`, so these tags understate the pattern. `सारे` for saadhe appears in several tolerant-mode rescues.

**Why it matters.** 100 instead of 250, or 5:00 instead of 5:30. Both look like normal values.

**What would help (suggestion).** Read times back in full ("saadhe paanch baje, subah") and confirm.

### 4. Phone digits: dropped, merged, or "double" not expanded

**What happens.** A digit is dropped, or "double" and "triple" are not turned into repeated digits, so the string is not ten digits long.

**Example.** `ph-001`, reference `mera number nau aath saat chhe paanch char teen do ek shunya hai`, stored value `9876543210`. `ph-003`, reference `number hai nau aath double saat chhe paanch char teen do ek`, stored value `9877654321`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| ph-001 | small | मेरा नमर 9, 8, 7, 6, 5, 4, 3, 2, 1 शूने है | `9876543210`, exact |
| ph-001 | large-v3-turbo | मेरा नमर 9-8-7-6-5-4-3-2-1 है | nothing, missing |
| ph-001 | fine-tune | मेरा नमर 98765432 एक शुने है | `9876543210`, exact |
| ph-003 | small | नम्ब है नु आट डबल साथ शे पांच चार तींदो एक | nothing, missing |
| ph-003 | large-v3-turbo | नम्ब है 9-8-7-6-5-3-2-1 | nothing, missing |
| ph-003 | fine-tune | नंब्ब है नौ आठ डबल साथ छः पांच चार तीन दो एक | nothing, missing |

In `ph-003`, `fine-tune` kept `डबल` and every digit word. The parser found nothing because `साथ` stands in for saat and is not a table word.

**How often.** `digit_drop`: 11 / 13 / 13. `double_triple_not_expanded`: 7 / 11 / 12. `digit_sequence_wrong`: 2 / 1 / 7. `digit_insertion`: 0 / 3 / 1. `digit_substitution`: 0 / 0 / 1. `phone_missing`: 4 / 0 / 0. Phone strict is 25.0% / 15.0% / 10.0%. Silent-wrong for phone is 0.0% for all three, because the parser returns no candidate unless exactly ten digits remain. A nine-digit number is scored as missing, not wrong, so the 0.0% is not a safety figure.

**Why it matters.** A number with a digit missing can reach the wrong person or no one. In `ph-001`, `large-v3-turbo` wrote nine digits where ten were spoken.

**What would help (suggestion).** Take digit strings on a keypad (DTMF), or read the number back digit by digit and check the length is ten.

### 5. Names: surname lost or respelt

**What happens.** The first name matches and the rest does not. The scorer finds names from a built-in list of about 50 names, companies and places, plus per-scenario aliases, so unlisted spellings count against the model.

**Example.** `nm-001`, reference `mera naam Rahul Sharma hai`, stored value `Rahul Sharma`. `nm-003`, reference `main Suresh Iyer bol raha hoon`, stored value `Suresh Iyer`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| nm-001 | small | मेरा नाम राहुल सर्मा है | `rahul`, wrong |
| nm-001 | large-v3-turbo | मेरा नाम राहुल सर्मा है. | `rahul`, wrong |
| nm-001 | fine-tune | मेरा नाम राहुल सर्मा है | `rahul`, wrong |
| nm-003 | small | میں سوریش آئیر بول رہا ہوں گے | nothing, missing |
| nm-003 | large-v3-turbo | मैं सुरेश अयर बोल रहा हूँ | `suresh`, wrong |
| nm-003 | fine-tune | माइन सुरेश आयर बोल रहा हूँ | `suresh`, wrong |

**How often.** `name_dropped`: 10 / 6 / 7. `name_replaced`: 3 / 7 / 8. Name-entity strict is 13.3% / 20.0% / 6.7%, and its silent-wrong rate is 20.0% / 40.0% / 46.7%. By slot type, `name` is 3/16, 3/16 and 1/16. The `name_replaced` tag says "a different known name was heard"; in these rows the first name matched and the surname did not.

**Why it matters.** A reader might accept `राहुल सर्मा`. A lookup that needs an exact spelling would not. Part of this score reflects the alias list.

**What would help (suggestion).** Ask the caller to spell the name or confirm it against a customer record, and do not match on the transcript spelling alone.

### 6. OTPs and codes: digit changes, letter loss

**What happens.** Digits are inserted, changed or lost in short codes, and letters spelled out one by one are mangled.

**Example.** `otp-002`, reference `OTP 482910 hai`, stored value `482910`. `otp-015`, reference `ऑर्डर आईडी ए एक्स 7 7 3 1`, stored value `AX7731`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| otp-002 | small | OTFE 482910 here. | `482910`, exact |
| otp-002 | large-v3-turbo | OTP 4,820,910 है. | `4820910`, wrong |
| otp-002 | fine-tune | autifee 480090 है | `480090`, wrong |
| otp-015 | small | Order ID A 1 7 7 3 1 | `A17731`, wrong |
| otp-015 | large-v3-turbo | और्डर आईदी एक साथ साथ तीन एक. | nothing, missing |
| otp-015 | fine-tune | और्दर आई डी एक साथ साथ तीन | nothing, missing |

For `otp-009`, the `small` hypothesis is a long run of repeated `ॉ` characters, and the PAN-like code was not transcribed.

**How often.** The tags are thin here: `letter_confusion` 1 / 0 / 0, `otp_missing` 1 / 0 / 0, `code_missing` 1 / 0 / 0, `digit_insertion` 0 / 3 / 1, `digit_substitution` 0 / 0 / 1. With 15 slots, read the category figures instead: otp-code strict is 26.7% / 46.7% / 13.3%, silent wrong 13.3% / 20.0% / 40.0%.

**Why it matters.** One changed digit fails a verification. A code with a swapped letter can match a different record.

**What would help (suggestion).** Collect OTPs by keypad, read them back digit by digit, and reject any string whose length differs from the expected one.

### 7. Self-correction ignored

**What happens.** The speaker retracts a value and gives a new one. The transcript keeps the retracted value, or garbles the new one.

**Example.** `sc-009`, reference `chaar, nahi paanch, nahi nahi, chhe... haan chhe tickets`, stored value `6`.

| model | hypothesis | parser read |
|---|---|---|
| small | चार, नहीं पांच, नहीं नहीं, सिएचेची, हांचे टिकट्ट्ट्ट्ट्ट्ट् | `5`, wrong |
| large-v3-turbo | चार नहीं पांच नहीं नहीं सीचेची हानचे टिकट्स | `5`, wrong |
| fine-tune | चार नहीं पांच नहीं नहीं सी एच एची हांचे टिकट्स | `5`, wrong |

All three kept the correction markers and garbled the final value. A scorer-side case: in `sc-001` (`mujhe tees... nahi chaalis kilo chahiye`, stored value `40`), `small` wrote `मुजे तीस, नहीं चालिस खिलो चाहिये`. Its transcript carries the correction, but `चालिस` is not a table spelling, so the parser read `30`. The other two models were exact.

**How often.** `correction_ignored`: 5 / 5 / 4. `correction_missing`: 1 / 0 / 0. Self-correction strict is 26.7% / 53.3% / 66.7%, silent wrong 26.7% / 33.3% / 33.3%.

**Why it matters.** The agent acts on the value the speaker took back: five tickets instead of six.

**What would help (suggestion).** When a number is followed by "nahi", "matlab" or "sorry", ask the caller to state the final value once more.

### 8. Time of day: AM/PM cue lost, date and weekday missing

**What happens.** The clock time is right and the part of the day is wrong, because the cue word is missing or written in a form the parser does not read. The tag is "right clock time, wrong half of the day".

**Example.** `cs-004`, reference `appointment ko reschedule kar do to tomorrow, dopahar teen baje`, stored value `15:00`. `cs-008`, reference `meeting ko postpone karte hain, next Monday shaam paune paanch baje`, time stored as `16:45`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| cs-004 | small | अपोईंट मेंद खो री स्केजूल कर दूटो तमारो, दो पहर तीन बजे | `03:00`, wrong |
| cs-004 | large-v3-turbo | अपोइंटमेंट को रिसकेजूल कर दूटू टमॉरो दो पहर तीन बजे | `03:00`, wrong |
| cs-004 | fine-tune | appointment खोरी स्केजूल कर दू टमौरो दो पहर टीन बजे | `03:00`, wrong |
| cs-008 | small | मिٹिंग को फोस्पोन करते हैं नेक्स्ट मुन्दे साम पने पांच भाजे | `04:45`, wrong |
| cs-008 | large-v3-turbo | मिटिंग को फोस्पोन करते हैं नेक्स्ट मुंदे साम पॉने पांच बाजे | `04:45`, wrong |
| cs-008 | fine-tune | मीटिंग को फोस्पोन करते हैं next मुन्दे शाम पने पांच बाजें | `16:45`, exact |

In `cs-004` all three wrote `दो पहर` as two words, while the parser lists `दोपहर`. In `cs-008` two models wrote `साम` for shaam. The weekday was missing in all three.

**How often.** `am_pm_flip`: 3 / 3 / 2. `time_missing`: 9 / 1 / 5. `date_missing`: 7 / 3 / 4. `weekday_missing`: 1 / 1 / 1. Time-date strict is 33.3% / 66.7% / 58.3%, silent wrong 4.2% / 12.5% / 0.0%.

**Why it matters.** A 3 a.m. appointment instead of 3 p.m. is a plausible-looking booking that the caller may not notice unless it is read back.

**What would help (suggestion).** Read times back with the part of the day in words, and ask when no cue word was found.

### 9. A slot inside a code-switched sentence is "dropped"

**What happens.** The report tags a code-switch slot as dropped when the parser finds nothing, even when the value is in the transcript.

**Example.** `cs-001`, reference `please mera mobile recharge fifty rupees ka kar do`, stored value `50`. `cs-005`, reference `mujhe ek EMI holiday chahiye, amount hai paanch hazaar`, stored value `5000`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| cs-001 | small | प्लीज मेरी मोबाल रीचाज 50 रुपीज का कार्दो | nothing, missing |
| cs-001 | large-v3-turbo | फ्लीज मेरी मोबाइल रिचार्ज 50 रुपीज का कार दो. | nothing, missing |
| cs-001 | fine-tune | फ्लीज़ मेरी मोबाइल रीचार्ज 50 रुपीज़ का कार्दो | nothing, missing |
| cs-005 | small | मुझे एक ये मैं होलिटे चाहिये, अमाँन्द है पान चाजार | nothing, missing |
| cs-005 | large-v3-turbo | मुझे एक EMI holiday चाहिए, amount है 5000. | nothing, missing |
| cs-005 | fine-tune | मुझे एक emei holiday चाहिए amount है 56,000 | nothing, missing |

All three models wrote `50` in `cs-001`. The parser needs a currency word it knows, and `रुपीज` is not in its table. In `cs-005`, `large-v3-turbo` has the right digits with no currency word, so it counts as missing. `fine-tune` wrote `56,000`, which is wrong, but it is also scored as missing, not as wrong.

**How often.** `switch_point_slot_dropped`: 12 / 11 / 8. Code-switch strict is 19.0% / 19.0% / 23.8% on 21 slots, below 25% for all three models. Part of that figure measures the parser, not the model.

**Why it matters.** The scorer errs in both directions: it undercounts the right digits in `cs-001` and misses the wrong value in `cs-005`.

**What would help (suggestion).** When the dialogue has just asked for an amount, accept a bare number, and still read it back.

### 10. Yes/no with negation: the category that mostly works

**What happens.** In these scenarios the yes/no words and the negation mostly survive transcription.

**Example.** `cf-004`, reference `nahi nahi, cancel mat karo`, stored value `no`. `cf-007`, reference `haan... matlab nahi, abhi mat bhejiye`, stored value `no`.

| id | model | hypothesis | parser read |
|---|---|---|---|
| cf-004 | small | नहीं नहीं क्यन्सल मैट करो | `no`, exact |
| cf-004 | large-v3-turbo | नहीं नहीं, cancel mat करो. | `no`, exact |
| cf-004 | fine-tune | नहीं नहीं cancel matte करो | `no`, exact |
| cf-007 | small | हान मत्लब नहीं, अभी मैद भेजिये | `no`, exact |
| cf-007 | large-v3-turbo | हान मतलब नहीं, अभी मैट भेजिये. | `no`, exact |
| cf-007 | fine-tune | हान मतलब नहीं अभी मैट भेजिए | `no`, exact |

**How often.** Strict is 73.3% / 86.7% / 93.3%, and silent wrong is 0.0% for all three. The failures are missing values: `confirm_missing` 4 / 2 / 1. In `cf-006` (`ji haan, ye number sahi hai`), all three wrote `जीहान`, which the parser did not read as yes. In `cf-001` (`haan bilkul theek hai`), `small` wrote `ہاں بالکل ٹک ہے` and `large-v3-turbo` wrote `ہان بلکل ٹھیک ہے`, both in Urdu script.

**Why it matters.** A missing answer can trigger a re-ask. A flipped answer cannot be caught that way, and none appeared here. There are 15 scenarios, scored by the first yes/no word after the last correction marker, so not every way of saying yes is covered.

**What would help (suggestion).** Treat a missing confirmation as "ask again", never as a default.

## Telephone line and noise

The robustness table gives the change from clean in strict points.

| model | clean strict | tel_mulaw | tel_loss5 | noise10 |
|---|---|---|---|---|
| small | 30.3% | -7.1 pts (23.2%) | -7.1 pts (23.2%) | -18.7 pts (11.6%) |
| large-v3-turbo | 42.6% | +0.0 pts (42.6%) | -5.2 pts (37.4%) | -8.4 pts (34.2%) |
| fine-tune | 40.0% | -1.3 pts (38.7%) | -0.6 pts (39.4%) | -5.2 pts (34.8%) |

- What changed: `small` at noise10 fell from 30.3% [22.9, 37.3] to 11.6% [7.1, 16.6]. These intervals do not overlap. At noise10, `small` vs `large-v3-turbo` (5 vs 40 slots won) and `small` vs `fine-tune` (9 vs 45) both give p < 0.0001.
- What did not clearly change: every telephone-condition interval overlaps its clean interval, for all three models. With one run per condition, moves of a few points are within noise. `large-v3-turbo` scored the same under mu-law as on clean audio (42.6%).
- Noise10 is the lowest condition for all three models, but for `large-v3-turbo` (34.2%) and `fine-tune` (34.8%) the interval still overlaps clean.
- Silent wrong does not follow accuracy: `small` at noise10 has the lowest strict silent-wrong rate in the table (5.8%), probably because less of its output contains a parseable value (not tested).

The degraded audio is made from the synthetic clean audio, so these conditions are not recordings of real phone lines or rooms.

## Silent wrong values

A missing value can prompt a re-ask. A wrong value can go straight through. The strict silent-wrong rates on clean audio are 11.0% / 19.4% / 20.6%, and the tolerant rates are 11.6% / 16.8% / 20.0%. By category (strict, clean): amount 10.0% / 30.0% / 26.7%, name-entity 20.0% / 40.0% / 46.7%, otp-code 13.3% / 20.0% / 40.0%. The two models with higher strict accuracy also have the higher silent-wrong rates. A likely reason is that `small` more often produces output with no readable value, but that was not tested.

Three real cases (clean audio):

- `amt-002`, reference `isme sirf pachas rupaye lagenge`, stored `50`. `large-v3-turbo` wrote `इसमें सिर्फ 25 रूपाय लगेंगे.` and the parser read `25`.
- `amt-012`, reference `2 lakh 50 hazaar rupaye ka transfer karna hai`, stored `250000`. `large-v3-turbo` wrote `2,000,000,000 रुपाये का ट्रांस्फर करना है.` and the parser read `2000000000`. `small` and `fine-tune` were both read as `1000`.
- `amt-024`, reference `teen hazaar chaar sau paanch rupaye baaki hain`, stored `3405`. `fine-tune` wrote `तीन हज़ार सौ पांच रूपाए बाकी हैं` and the parser read `3105`. `small` and `large-v3-turbo` were exact.

Upper-bound caveat: the strict parser reads part of a spelled-out number when one word is not a table word. `बारे हज़ार पाँच सौ` becomes `हज़ार पाँच सौ`, which is 1500. The strict silent-wrong rate is therefore an upper bound on what a person would call a wrong number heard. The scorer also errs the other way: `cs-005` for `fine-tune` and nine-digit phone numbers count as missing.

## What this does not tell you

- The audio is synthetic text-to-speech from macOS `say` voices (by default Lekha for Devanagari text and English-India voices for Roman text), not real callers. Roman-script Hinglish read by an English voice has an unnatural accent.
- Each model ran once per condition. There is no run-to-run variance, and the bootstrap interval only reflects which scenarios were drawn. With 15 to 30 scenarios per category, the intervals are wide.
- The scorer reads text through a rule-based parser, which stands in for an agent's value extraction. A lower strict score can partly reflect a spelling the parser does not know.
- Tolerant mode is rule-based and an upper bound. It can read a wrong word as a number and refuse a word a person would read (`cs-020` and `sc-008` for `small`, `amt-006` for `large-v3-turbo`).
- Pattern tags are guesses, not diagnoses. In `cs-001` and `sc-001` the tag describes the parser as much as the model.
- No real callers, no real phone calls and no deployed agent were tested.
- `fine-tune` was trained on real speech and tested here on synthetic speech. Its numbers are not a verdict on it.
- 72 spelling variants were added to the strict parser's tables after the first runs of these three models. Strict numbers for them are therefore slightly favourable compared with an unseen model.
- The scenarios were written by one person and are not a sample of real call traffic.

## Reproduce

The pack lives in `failurepack/`. Audio is generated locally with macOS `say` and ffmpeg. The runner makes no network calls itself; faster-whisper downloads a model by name on first use.

```
python3 -m venv .venv && .venv/bin/pip install -e '.[audio,dev]'
.venv/bin/python -m failurepack.synth --scenarios failurepack/scenarios/scenarios.jsonl --out audio --limit 20
python examples/run_faster_whisper.py --audio-dir audio --model small --out-dir hyps
python examples/run_faster_whisper.py --audio-dir audio --model large-v3-turbo --out-dir hyps
.venv/bin/python -m failurepack.score --scenarios failurepack/scenarios/scenarios.jsonl \
    --hyps hyps/hyps_small_clean.jsonl --out scores_small_clean.json
.venv/bin/python -m failurepack.report --scores scores_small_clean.json --out FAILURES.md
python examples/compare_models.py --scores-dir runs/scores \
    --models "small=faster-whisper small,turbo=faster-whisper large-v3-turbo,lora=Hinglish LoRA fine-tune (whisper-small, int8)" \
    --conditions clean,tel_mulaw,tel_loss5,noise10 --out runs/COMPARISON.md
```

Notes: `--limit 20` synthesises only the first 20 scenarios; drop it for all 150. Score each condition separately, because the condition lives in the hypothesis file name. For `compare_models.py`, name score files `<key>_<condition>.json`. A local model directory can be passed to `--model`. The fine-tune is not part of this repo. Run the tests with `.venv/bin/python -m pytest -q`.

## Data

`results/` holds the outputs behind every number above.

- `results/hyps/`: transcripts, one JSON line per scenario, `hyps_<model>_<condition>.jsonl`, 12 files. The model labels are `small`, `large-v3-turbo` and `ct2-int8`; `ct2-int8` is the fine-tune's int8 build.
- `results/scores/`: per-slot scores for each model and condition, `<key>_<condition>.json`, 12 files with keys `small`, `turbo` and `lora` (`lora` is the fine-tune). Each has `meta`, `rows` and `aggregate`.
- `results/reports/`: `FAILURES_small_clean.md`, `FAILURES_turbo_clean.md` and `FAILURES_lora_clean.md`, the pattern tables and tolerance audits.
- `results/COMPARISON.md`: the headline, category, robustness and significance tables.

No audio is stored in `results/`; regenerate it with the commands above. Licence: Apache License 2.0 (see `LICENSE`).
