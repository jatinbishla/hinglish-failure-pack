# Three-model comparison on the Hinglish failure pack

This report compares 3 speech-to-text setups on 150 scenarios and 155 stored slots (amounts, phone digits, times, dates, codes, names, yes/no, self-corrections). The audio is synthetic text-to-speech, each model was run once per condition, and there are no repeats, so differences between models can be noise. Conditions: `clean`, `tel_mulaw`, `tel_loss5`, `noise10`.

Models:

- `small`: faster-whisper small
- `turbo`: faster-whisper large-v3-turbo
- `lora`: Hinglish LoRA fine-tune (whisper-small, int8)

Strict accuracy counts a slot as right only when the first value the parser finds equals the stored one. Tolerant accuracy first maps phonetic spelling variants of Hindi number words to the words the parser knows, so it is an upper bound that trades strictness for readability; strict is the primary number. See the [README](../README.md) for the exact rules.

## Headline

| model | condition | strict acc (95% CI) | tolerant acc (95% CI) | silent-wrong strict -> tolerant | critical-fail strict / tolerant |
|---|---|---|---|---|---|
| small | clean | 30.3% [22.9, 37.3] | 37.4% [28.9, 44.8] | 11.0% -> 11.6% | 70.7% / 63.3% |
| small | tel_mulaw | 23.2% [16.7, 30.3] | 29.0% [22.2, 36.6] | 14.8% -> 15.5% | 77.3% / 72.0% |
| small | tel_loss5 | 23.2% [16.8, 29.6] | 31.6% [24.3, 39.4] | 16.1% -> 14.8% | 78.0% / 69.3% |
| small | noise10 | 11.6% [7.1, 16.6] | 14.8% [9.6, 20.3] | 5.8% -> 8.4% | 88.7% / 86.0% |
| turbo | clean | 42.6% [34.9, 49.7] | 50.3% [41.8, 57.7] | 19.4% -> 16.8% | 58.7% / 50.7% |
| turbo | tel_mulaw | 42.6% [34.8, 50.3] | 46.5% [38.8, 53.9] | 20.0% -> 18.7% | 58.7% / 54.7% |
| turbo | tel_loss5 | 37.4% [29.7, 45.1] | 40.6% [33.1, 48.4] | 19.4% -> 17.4% | 64.0% / 60.7% |
| turbo | noise10 | 34.2% [27.1, 41.5] | 37.4% [30.3, 44.5] | 15.5% -> 16.1% | 67.3% / 64.0% |
| lora | clean | 40.0% [31.8, 47.7] | 43.9% [35.7, 51.6] | 20.6% -> 20.0% | 61.3% / 58.0% |
| lora | tel_mulaw | 38.7% [31.0, 46.8] | 41.3% [33.8, 49.0] | 20.0% -> 20.0% | 62.7% / 60.7% |
| lora | tel_loss5 | 39.4% [31.6, 47.1] | 43.2% [35.1, 51.0] | 18.7% -> 18.1% | 61.3% / 57.3% |
| lora | noise10 | 34.8% [26.5, 42.6] | 36.8% [28.9, 44.4] | 18.7% -> 18.1% | 66.7% / 64.7% |

Intervals are bootstrap 95% intervals over scenarios (1000 resamples, seed 0), where the score files carry them. Critical fail means at least one slot in the scenario was not right.

## By category (clean)

| category | slots | small strict / tolerant | turbo strict / tolerant | lora strict / tolerant |
|---|---|---|---|---|
| amount | 30 | 30.0% / 43.3% | 40.0% / 60.0% | 46.7% / 56.7% |
| code-switch | 21 | 19.0% / 23.8% | 19.0% / 28.6% | 23.8% / 28.6% |
| confirm-negation | 15 | 73.3% / 73.3% | 86.7% / 86.7% | 93.3% / 93.3% |
| name-entity | 15 | 13.3% / 13.3% | 20.0% / 20.0% | 6.7% / 6.7% |
| otp-code | 15 | 26.7% / 33.3% | 46.7% / 46.7% | 13.3% / 13.3% |
| phone | 20 | 25.0% / 25.0% | 15.0% / 15.0% | 10.0% / 15.0% |
| self-correction-bargein | 15 | 26.7% / 40.0% | 53.3% / 66.7% | 66.7% / 66.7% |
| time-date | 24 | 33.3% / 45.8% | 66.7% / 75.0% | 58.3% / 62.5% |

## Robustness: change from clean in strict points

| model | clean strict | tel_mulaw | tel_loss5 | noise10 |
|---|---|---|---|---|
| small | 30.3% | -7.1 pts (23.2%) | -7.1 pts (23.2%) | -18.7 pts (11.6%) |
| turbo | 42.6% | +0.0 pts (42.6%) | -5.2 pts (37.4%) | -8.4 pts (34.2%) |
| lora | 40.0% | -1.3 pts (38.7%) | -0.6 pts (39.4%) | -5.2 pts (34.8%) |

A positive change means the degraded audio scored higher than clean for that model; with one run per condition and these interval widths, small moves in either direction are within noise.

## Significance

### Confidence intervals, clean strict

| pair | first | second | result |
|---|---|---|---|
| small vs turbo | 30.3% [22.9, 37.3] | 42.6% [34.9, 49.7] | intervals overlap; no winner is claimed |
| small vs lora | 30.3% [22.9, 37.3] | 40.0% [31.8, 47.7] | intervals overlap; no winner is claimed |
| turbo vs lora | 42.6% [34.9, 49.7] | 40.0% [31.8, 47.7] | intervals overlap; no winner is claimed |

### Paired per-slot comparison, strict

Same slots across models. `A only` is the count of slots A got right and B wrong; `B only` is the reverse. p is a two-sided exact sign test (binomial, p = 0.5) on those discordant slots; slots both got right or both got wrong do not enter it. Slots are not fully independent (some share a scenario), so treat p as approximate.

| condition | pair (A vs B) | slots | A only | B only | p | reading |
|---|---|---|---|---|---|---|
| clean | small vs turbo | 155 | 12 | 31 | 0.0054 | difference unlikely to be chance alone |
| clean | small vs lora | 155 | 18 | 33 | 0.0489 | difference unlikely to be chance alone |
| clean | turbo vs lora | 155 | 22 | 18 | 0.6358 | not distinguishable |
| noise10 | small vs turbo | 155 | 5 | 40 | <0.0001 | difference unlikely to be chance alone |
| noise10 | small vs lora | 155 | 9 | 45 | <0.0001 | difference unlikely to be chance alone |
| noise10 | turbo vs lora | 155 | 20 | 21 | 1.0000 | not distinguishable |

With 6 comparisons of this kind, a p below 0.05 can appear by chance; none of this is corrected for multiple tests.

## Silent-wrong spotlight (clean)

Clean slots where at least one model produced a wrong value (a value of the right type, but not the stored one) and either two or more models produced the same wrong value or the models disagree. 44 slots qualify; the first 12 by id are shown. `none` means the parser found no candidate.

### amt-002 (slot 0, amount; models disagree)

- reference: isme sirf pachas rupaye lagenge
- expected value: `50`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | इस में सेर्फ पच्च रूपाय लगेंगे | `none` | missing |
| turbo | इसमें सिर्फ 25 रूपाय लगेंगे. | `25` | wrong |
| lora | इसमें सिर्फ 50 रूपाएँ लगेंगे | `50` | exact |

### amt-003 (slot 0, amount; models disagree)

- reference: मेरा बिल ढाई सौ रुपये का आया है
- expected value: `250`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | मेरा बिल भाई सो रुपे का आया है | `none` | missing |
| turbo | मेरा बिल्द 200 रुपे का आया है. | `200` | wrong |
| lora | मेरा बिल्भाई सौ रुपये का आया है | `100` | wrong |

### amt-005 (slot 0, amount; models disagree)

- reference: mujhe do lakh pachas hazaar ka loan chahiye
- expected value: `250000`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | मुजे दो लेएक पाचस हाजार का लों चाहे | `250000` | exact |
| turbo | मुझे दो लेख पाचस हजार का लोन चाहे. | `50000` | wrong |
| lora | मुझे दो लेख पाँचस हज़ार का लोन चाहे | `1000` | wrong |

### amt-010 (slot 0, amount; models disagree)

- reference: मुझे बारह हज़ार पाँच सौ रुपये वापस चाहिए
- expected value: `12500`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | मुजी बारे हाजार पाज सो रुपे वापस चाहिए | `1000` | wrong |
| turbo | मुझे 12,500 रुपए वापस चाहिए. | `12500` | exact |
| lora | मुझे बारे हज़ार पाँच सौ रुपये वापस चाहिए | `1500` | wrong |

### amt-012 (slot 0, amount; shared wrong value)

- reference: 2 lakh 50 hazaar rupaye ka transfer karna hai
- expected value: `250000`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | तुलक पोजित हजार रूपाये का त्रान्स्फर करना है | `1000` | wrong |
| turbo | 2,000,000,000 रुपाये का ट्रांस्फर करना है. | `2000000000` | wrong |
| lora | ट्यू लैक्पॉज़िट हज़ार रुपाए का ट्रांसफ़ करना है | `1000` | wrong |

### amt-017 (slot 0, amount; shared wrong value)

- reference: ek lakh paintalis hazaar rupaye salary hai meri
- expected value: `145000`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | ایک لیکھ 45 ہزار روپائے سیلیری ہے مری | `none` | missing |
| turbo | एक लेख 45,000 रुपाए सेलेरी है मेरी. | `45000` | wrong |
| lora | कैक लेइक 45,000 रूपाइये सैलेरी है मैरी | `45000` | wrong |

### amt-019 (slot 0, amount; models disagree)

- reference: डेढ़ लाख रुपये की FD karwani hai
- expected value: `150000`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | देर लात रुपै की अप्टी कर्वानी है | `none` | missing |
| turbo | देर लाख रुपए की FD करवानी है. | `100000` | wrong |
| lora | देड़ लाथ रुपया की fd करवानी है | `none` | missing |

### amt-020 (slot 0, amount; models disagree)

- reference: do sau pachas rupaye extra charge lagega
- expected value: `250`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | 250 रूपाए एकस्ट चाज लगेगा | `250` | exact |
| turbo | दो सो पच्छस रूपाए एक्स्टर चार्ज लगेगा. | `25` | wrong |
| lora | 250 रूप आए extra charge लगेगा | `none` | missing |

### amt-021 (slot 0, amount; shared wrong value)

- reference: ek crore pachas lakh ka project hai
- expected value: `15000000`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | अग्क्रोर पच्छास लेग का प्रजेक्त है | `none` | missing |
| turbo | एक क्रोर पैचास लेख का प्रजेक्ट है, | `10000000` | wrong |
| lora | एक क्रोर पैचास लेख का प्रजेक्ट है | `10000000` | wrong |

### amt-024 (slot 0, amount; models disagree)

- reference: teen hazaar chaar sau paanch rupaye baaki hain
- expected value: `3405`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | 3405 रूपाये बाखी हैं | `3405` | exact |
| turbo | 3,405 रूपाएं बाकी हैं | `3405` | exact |
| lora | तीन हज़ार सौ पांच रूपाए बाकी हैं | `3105` | wrong |

### amt-030 (slot 0, amount; models disagree)

- reference: payment pachpan hazaar aath sau pachas rupaye ki thi
- expected value: `55850`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | फेमिन्त पच्पन फज्टार आट्सो पच्चस रुपाये की ती | `25` | wrong |
| turbo | फेमेंट 55,825 रुपाये की थी. | `55825` | wrong |
| lora | फेमेंट 558155 रुपाइय की थी | `558155` | wrong |

### cs-003 (slot 0, code; models disagree)

- reference: मेरा ऑर्डर कल deliver होना था but abhi tak nahi aaya, order ID O D 9 9 1 2 hai
- expected value: `OD9912`

| model | hypothesis | candidate value | status |
|---|---|---|---|
| small | मेरा अडर कल दिलिवर हूना था बत अभी तक नहीं आई आई आई आई अडर अदी अडी नो नो एक दो है | `none` | missing |
| turbo | मेरा order कल डिलिवर होना था बट अब ही तक नहीं AAYA, order IDOD9912 है. | `IDOD9912` | wrong |
| lora | मेरा ऑर्दर कल डिलिवर होना था बर्त अभी तक नहीं a a y ओर्दर i do d nine nine एक दो है | `I2D9912` | wrong |

## Hard for everyone (clean)

Categories and slot types where every model's strict accuracy is below 25% on clean (small, turbo, lora). Counts are right slots over total slots.

| group | name | slots | small | turbo | lora |
|---|---|---|---|---|---|
| category | code-switch | 21 | 4/21 (19.0%) | 4/21 (19.0%) | 5/21 (23.8%) |
| category | name-entity | 15 | 2/15 (13.3%) | 3/15 (20.0%) | 1/15 (6.7%) |
| slot type | name | 16 | 3/16 (18.8%) | 3/16 (18.8%) | 1/16 (6.2%) |

## Caveats

- The audio is synthetic. English-India text-to-speech voices read Roman-script Hinglish with an unnatural accent, so this is a stress test, not a measure of real callers.
- Each model was run once per condition. There are no repeated runs, no seeds varied, and no check on run-to-run variation of the decoder.
- The scorer reads values from text. Speech-to-text often writes Hindi number words in spellings the parser does not know, so strict accuracy under-counts what a person would read; the limits are described in the [README](../README.md).
- A strict parser can read part of a spelled-out number: if one word of the phrase is not a table word, it reads the rest (for example `सौ` alone as 100), so silent-wrong in strict mode is an upper bound on wrong numbers heard.
- Tolerant mode is an upper bound. Its phonetic rules are hand-made, can read a wrong word as a number, and can refuse a word a person would read; the audit in each model's FAILURES file lists such cases.
- The fine-tuned model was trained on real speech, and these tests use synthetic speech. Do not read its numbers as a general verdict on the fine-tune or on how it behaves with real callers.
- Models differ in script and spelling habits (Devanagari versus Roman output), which interacts with the scorer; a lower strict score can partly reflect spelling the parser does not know rather than a wrong word heard.
