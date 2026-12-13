# Failure report

150 scored hypotheses, 155 slots. Strict slot accuracy 30.3% (95% CI 23–37%), silent-wrong rate 11.0%, mean WER 96.2%.

Spelling-tolerant mode (misspelt number-like words mapped to table words): strict accuracy 37.4%, silent-wrong rate 11.6%. This is an upper bound that trades strictness for readability; the strict figures are the primary ones.

This is a probe, not a leaderboard. Confidence intervals come from a seeded bootstrap over scenarios and are wide at this sample size. Pattern tags are rule-based guesses from the candidates the parser found.

## By category

| category | scenarios | slots | strict | tolerant strict | lenient | silent wrong | tolerant silent wrong | critical fail | WER | strict 95% CI |
|---|---|---|---|---|---|---|---|---|---|---|
| amount | 30 | 30 | 30.0% | 43.3% | 30.0% | 10.0% | 10.0% | 70.0% | 95.9% | 13–47% |
| code-switch | 20 | 21 | 19.0% | 23.8% | 19.0% | 19.0% | 23.8% | 80.0% | 89.1% | 5–38% |
| confirm-negation | 15 | 15 | 73.3% | 73.3% | 73.3% | 0.0% | 0.0% | 26.7% | 88.9% | 47–93% |
| name-entity | 15 | 15 | 13.3% | 13.3% | 13.3% | 20.0% | 20.0% | 86.7% | 88.2% | 0–33% |
| otp-code | 15 | 15 | 26.7% | 33.3% | 26.7% | 13.3% | 13.3% | 73.3% | 115.4% | 7–47% |
| phone | 20 | 20 | 25.0% | 25.0% | 25.0% | 0.0% | 0.0% | 75.0% | 109.0% | 5–45% |
| self-correction-bargein | 15 | 15 | 26.7% | 40.0% | 33.3% | 26.7% | 33.3% | 73.3% | 92.1% | 7–53% |
| time-date | 20 | 24 | 33.3% | 45.8% | 33.3% | 4.2% | 0.0% | 75.0% | 90.7% | 14–52% |

## Ten worst scenarios

### cs-008 (code-switch, difficulty 3, clean)
- reference: meeting ko postpone karte hain, next Monday shaam paune paanch baje
- hypothesis: मिٹिंग को फोस्पोन करते हैं नेक्स्ट मुन्दे साम पने पांच भाजे
- weekday expected `mon`, found nothing → `switch_point_slot_dropped`
- time expected `16:45`, found 04:45 → `am_pm_flip`

### td-017 (time-date, difficulty 3, clean)
- reference: paune baarah baje khaana lagega, teen December ko
- hypothesis: अने बारबाजे खाना लगेगा तीं धिसमबको
- time expected `11:45`, found nothing → `time_missing`
- date expected `03-12`, found nothing → `date_missing`

### cs-004 (code-switch, difficulty 2, clean)
- reference: appointment ko reschedule kar do to tomorrow, dopahar teen baje
- hypothesis: अपोईंट मेंद खो री स्केजूल कर दूटो तमारो, दो पहर तीन बजे
- time expected `15:00`, found 03:00 → `am_pm_flip`

### amt-012 (amount, difficulty 2, clean)
- reference: 2 lakh 50 hazaar rupaye ka transfer karna hai
- hypothesis: तुलक पोजित हजार रूपाये का त्रान्स्फर करना है
- amount expected `250000`, found 1000 → `amount_wrong_value`

### amt-030 (amount, difficulty 3, clean)
- reference: payment pachpan hazaar aath sau pachas rupaye ki thi
- hypothesis: फेमिन्त पच्पन फज्टार आट्सो पच्चस रुपाये की ती
- amount expected `55850`, found 25 → `amount_wrong_value`

### cs-019 (code-switch, difficulty 3, clean)
- reference: dekho bhai, dinner ka reservation raat ke aath baje ka hai, table for four log
- hypothesis: देखो भाई दिनर क्या रेजवेशन राद के आत बजे का है तेबल फोर लोग
- time expected `20:00`, found 08:00 → `am_pm_flip`

### nm-001 (name-entity, difficulty 1, clean)
- reference: mera naam Rahul Sharma hai
- hypothesis: मेरा नाम राहुल सर्मा है
- name expected `Rahul Sharma`, found rahul → `name_replaced`

### nm-012 (name-entity, difficulty 2, clean)
- reference: account holder ka naam Anjali Nair hai
- hypothesis: अकाउन्त होल्दा का नाम अंजली नायर है
- name expected `Anjali Nair`, found nair → `name_replaced`

### sc-001 (self-correction-bargein, difficulty 1, clean)
- reference: mujhe tees... nahi chaalis kilo chahiye
- hypothesis: मुजे तीस, नहीं चालिस खिलो चाहिये
- correction expected `40`, found 30 → `correction_ignored`

### sc-009 (self-correction-bargein, difficulty 3, clean)
- reference: chaar, nahi paanch, nahi nahi, chhe... haan chhe tickets
- hypothesis: चार, नहीं पांच, नहीं नहीं, सिएचेची, हांचे टिकट्ट्ट्ट्ट्ट्ट्
- correction expected `6`, found 5 → `correction_ignored`

## What broke

| pattern | count | share | meaning |
|---|---|---|---|
| `amount_missing` | 21 | 19.4% | No amount value found in the hypothesis at all. |
| `switch_point_slot_dropped` | 12 | 11.1% | Slot missing in a code-switch sentence, at or near the language switch. |
| `digit_drop` | 11 | 10.2% | One or more spoken digits or characters missing. |
| `name_dropped` | 10 | 9.3% | Name not found in the hypothesis. |
| `time_missing` | 9 | 8.3% | No time value found in the hypothesis at all. |
| `date_missing` | 7 | 6.5% | No date value found in the hypothesis at all. |
| `double_triple_not_expanded` | 7 | 6.5% | 'double' / 'triple' digits lost or collapsed, so the digit string is too short. |
| `correction_ignored` | 5 | 4.6% | Self-correction not honoured: the hypothesis keeps the value the speaker retracted. |
| `confirm_missing` | 4 | 3.7% | No confirm value found in the hypothesis at all. |
| `phone_missing` | 4 | 3.7% | No phone value found in the hypothesis at all. |
| `am_pm_flip` | 3 | 2.8% | Right clock time, wrong half of the day. |
| `amount_wrong_value` | 3 | 2.8% | Amount present but a different value (not a pure scale or fraction slip). |
| `name_replaced` | 3 | 2.8% | A different known name was heard instead. |
| `digit_sequence_wrong` | 2 | 1.9% | Digit string differs in a way that is not a plain drop, insertion or substitution. |
| `code_missing` | 1 | 0.9% | No code value found in the hypothesis at all. |
| `correction_missing` | 1 | 0.9% | No correction value found in the hypothesis at all. |
| `fraction_word_misread` | 1 | 0.9% | dedh / dhai / saadhe / sava / paune amount came out as a different value. |
| `letter_confusion` | 1 | 0.9% | Same length, one or more spelled letters replaced (B/D/E/P/T/C style). |
| `otp_missing` | 1 | 0.9% | No otp value found in the hypothesis at all. |
| `time_half_hour_error` | 1 | 0.9% | saadhe / paune / sava / dedh / dhai time with the wrong minutes. |
| `weekday_missing` | 1 | 0.9% | No weekday value found in the hypothesis at all. |

### amount_missing
- amt-001: expected `150`, found nothing. heard: मेरा बिल देड सो रुपाये का है
- amt-002: expected `50`, found nothing. heard: इस में सेर्फ पच्च रूपाय लगेंगे
- amt-003: expected `250`, found nothing. heard: मेरा बिल भाई सो रुपे का आया है

### switch_point_slot_dropped
- cs-001: expected `50`, found nothing. heard: प्लीज मेरी मोबाल रीचाज 50 रुपीज का कार्दो
- cs-005: expected `5000`, found nothing. heard: मुझे एक ये मैं होलिटे चाहिये, अमाँन्द है पान चाजार
- cs-006: expected `300000`, found nothing. heard: मेरा क्रेटिट कोड लिमिट टीन लाद का है, और सब आपार नहीं जायना.

### digit_drop
- ph-002: expected `9876501234`, found nothing. heard: 987 crore 65 lakh 1234 pe khol kar lijiye
- ph-004: expected `9887265143`, found nothing. heard: मेरे नम्बर नुवात अथ साथ दूख चेख फाज एक चार तीन है
- ph-008: expected `9431256789`, found nothing. heard: No. 943-125-678

### name_dropped
- nm-002: expected `Priya Gupta`, found nothing. heard: मेरा नाम प्रियागुत्त है
- nm-003: expected `Suresh Iyer`, found nothing. heard: میں سوریش آئیر بول رہا ہوں گے
- nm-004: expected `Mohammed Irfan`, found nothing. heard: بکنگ محمد ارفان کے نام پے کار دو

### time_missing
- td-002: expected `05:30`, found nothing. heard: सुब सारे पाच भजे उठना है
- td-003: expected `17:45`, found nothing. heard: शाम को पाने चे बजे आजाना
- td-006: expected `14:30`, found nothing. heard: दोपहर द्हाई बाजे दिलिवरी आएगी

### date_missing
- td-009: expected `05-03`, found nothing. heard: अपान्च मार्च को है
- td-010: expected `15-08`, found nothing. heard: अपन्द्र अंगस्त को अफिस बैंड रहेगा
- td-011: expected `21-01`, found nothing. heard: मेरा बर्ठदे एकीस जनवरी को है

### double_triple_not_expanded
- ph-003: expected `9877654321`, found nothing. heard: नम्ब है नु आट डबल साथ शे पांच चार तींदो एक
- ph-012: expected `6665443210`, found nothing. heard: अल्टनेत नम्वट्रिपल चेषे पाँज दबल चार तिंदू एक्षन्या है
- ph-014: expected `9988762134`, found nothing. heard: मैर नुम्बडबल नुबडबल आट साथ चे दो एक तीन चार है

### correction_ignored
- sc-001: expected `40`, found 30. heard: मुजे तीस, नहीं चालिस खिलो चाहिये
- sc-002: expected `7`, found 5, 7. heard: अडर पांच मतलप सात अटेंस का है
- sc-009: expected `6`, found 5. heard: चार, नहीं पांच, नहीं नहीं, सिएचेची, हांचे टिकट्ट्ट्ट्ट्ट्ट्

### confirm_missing
- cf-001: expected `yes`, found nothing. heard: ہاں بالکل ٹک ہے
- cf-003: expected `yes`, found nothing. heard: हा, हा, तीख है, कादो
- cf-006: expected `yes`, found nothing. heard: जीहान ये नमब सही है

### phone_missing
- ph-005: expected `9994825763`, found nothing. heard: मैर वाट्साप नमवर प्रपल नाईचार आद्दुपान साथ शेटीन है
- ph-010: expected `7339862514`, found nothing. heard: मर नम्ब साथ धबलती नो आच्छे डो पांचे ख्चार है
- ph-016: expected `9123456780`, found nothing. heard: आप नावरब भारग करोर चाूँटीस लाक चपन हाजार साथसो आसी पर कोल कर सकते हैं

### am_pm_flip
- cs-004: expected `15:00`, found 03:00. heard: अपोईंट मेंद खो री स्केजूल कर दूटो तमारो, दो पहर तीन बजे
- cs-008: expected `16:45`, found 04:45. heard: मिٹिंग को फोस्पोन करते हैं नेक्स्ट मुन्दे साम पने पांच भाजे
- cs-019: expected `20:00`, found 08:00. heard: देखो भाई दिनर क्या रेजवेशन राद के आत बजे का है तेबल फोर लोग

### amount_wrong_value
- amt-010: expected `12500`, found 1000. heard: मुजी बारे हाजार पाज सो रुपे वापस चाहिए
- amt-012: expected `250000`, found 1000. heard: तुलक पोजित हजार रूपाये का त्रान्स्फर करना है
- amt-030: expected `55850`, found 25. heard: फेमिन्त पच्पन फज्टार आट्सो पच्चस रुपाये की ती

### name_replaced
- nm-001: expected `Rahul Sharma`, found rahul. heard: मेरा नाम राहुल सर्मा है
- nm-009: expected `Deepika Menon`, found menon. heard: MRS दिपिका मेनन से बात करनी है
- nm-012: expected `Anjali Nair`, found nair. heard: अकाउन्त होल्दा का नाम अंजली नायर है

### digit_sequence_wrong
- ph-019: expected `7014253698`, found nothing. heard: Number Hair plus 91, the 74 25th of October 2025 3698
- otp-013: expected `SAVE20`, found SEVE20LAGADO. heard: coupon code SEVE20Lagado

### code_missing
- otp-009: expected `ABCPS4321K`, found nothing. heard: ॐ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ ॉ…

### correction_missing
- sc-014: expected `15`, found nothing. heard: 16.08, 15.15% discount chahi

### fraction_word_misread
- cs-014: expected `150`, found 100. heard: Mara Flan Upgrade Card Do, Unlimited Wala, Dead 100 Rupees Wala

### letter_confusion
- otp-015: expected `AX7731`, found A17731. heard: Order ID A 1 7 7 3 1

### otp_missing
- otp-003: expected `933601`, found nothing. heard: अटीपी भोल रहा हून नो धबल ठींचे शूनेक

### time_half_hour_error
- td-001: expected `05:30`, found 05:00. heard: मितिंग सारे पान्च बजे है

### weekday_missing
- td-014: expected `mon`, found nothing. heard: सोंवार को शाम चार बजे कोल कारना

## Tolerance audit

Spelling-tolerant mode maps a misspelt number-like word to a table word when it is a unique, close phonetic match (see README). Strict numbers above are untouched. Every slot whose reading changed is listed here.

### Rescued: not strict, strict under tolerance (11)

| id | condition | slot | expected | tolerant found | heard → table word | hypothesis |
|---|---|---|---|---|---|---|
| amt-001 | clean | amount | `150` | 150 | सो → sau | मेरा बिल देड सो रुपाये का है |
| amt-009 | clean | amount | `125000` | 125000 | लेग → lakh | कुल मिलाके सवा लेग रूपाये बान रहे हैं |
| amt-014 | clean | amount | `350000` | 350000 | सारे → saadhe, लेख → lakh | सारे तीन लेख में गारी निकल जाएगी |
| amt-027 | clean | amount | `20000` | 20000 | रोपे → rupaye | 20,000 रोपे महीने का खर्जा है |
| td-001 | clean | time | `05:30` | 05:30 | सारे → saadhe | मितिंग सारे पान्च बजे है |
| td-002 | clean | time | `05:30` | 05:30 | सारे → saadhe, भजे → baje | सुब सारे पाच भजे उठना है |
| td-003 | clean | time | `17:45` | 17:45 | चे → chhe, पाने → paune | शाम को पाने चे बजे आजाना |
| otp-004 | clean | otp | `3335` | 3335 | पान्ज → paanch | कोड हे ट्रिपल तीन पान्ज |
| cs-013 | clean | time | `05:00` | 05:00 | भाजे → baje | आप आप फ्लीज खुल बैख करीए after 5 भाजे, I'm in a meeting rig… |
| sc-003 | clean | amount | `300` | 300 | सो → sau | मैर बिल्दुसाव नहीं, तीन सो रुपे का है |
| sc-004 | clean | time | `04:00` | 04:00 | bajay → baje | U.M. V.O. delivery team Bajay sorry 4 Bajay Kharwadu |

### Missing turned into a wrong value by tolerance (2)

| id | condition | slot | expected | tolerant found | heard → table word | hypothesis |
|---|---|---|---|---|---|---|
| cs-020 | clean | amount | `350` | 300 | सो → sau | प्लीस काम करो मेरा डेटा पैक साभे तीन सो रुपाये का अक्तिवेट … |
| sc-008 | clean | time | `09:00` | 08:00 | भाजे → baje | कल सुब आत भाजे, नहीं नव भाजे की मिटिंग रखिये |

### Strict before, not strict under tolerance (0)

None.
