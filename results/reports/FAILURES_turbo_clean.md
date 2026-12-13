# Failure report

150 scored hypotheses, 155 slots. Strict slot accuracy 42.6% (95% CI 35–50%), silent-wrong rate 19.4%, mean WER 89.2%.

Spelling-tolerant mode (misspelt number-like words mapped to table words): strict accuracy 50.3%, silent-wrong rate 16.8%. This is an upper bound that trades strictness for readability; the strict figures are the primary ones.

This is a probe, not a leaderboard. Confidence intervals come from a seeded bootstrap over scenarios and are wide at this sample size. Pattern tags are rule-based guesses from the candidates the parser found.

## By category

| category | scenarios | slots | strict | tolerant strict | lenient | silent wrong | tolerant silent wrong | critical fail | WER | strict 95% CI |
|---|---|---|---|---|---|---|---|---|---|---|
| amount | 30 | 30 | 40.0% | 60.0% | 40.0% | 30.0% | 23.3% | 60.0% | 91.3% | 23–57% |
| code-switch | 20 | 21 | 19.0% | 28.6% | 19.0% | 19.0% | 19.0% | 80.0% | 85.8% | 5–36% |
| confirm-negation | 15 | 15 | 86.7% | 86.7% | 86.7% | 0.0% | 0.0% | 13.3% | 80.3% | 67–100% |
| name-entity | 15 | 15 | 20.0% | 20.0% | 20.0% | 40.0% | 40.0% | 80.0% | 86.5% | 0–40% |
| otp-code | 15 | 15 | 46.7% | 46.7% | 46.7% | 20.0% | 20.0% | 53.3% | 86.7% | 20–73% |
| phone | 20 | 20 | 15.0% | 15.0% | 15.0% | 0.0% | 0.0% | 85.0% | 102.1% | 0–30% |
| self-correction-bargein | 15 | 15 | 53.3% | 66.7% | 60.0% | 33.3% | 33.3% | 46.7% | 88.4% | 27–80% |
| time-date | 20 | 24 | 66.7% | 75.0% | 66.7% | 12.5% | 4.2% | 40.0% | 87.8% | 48–86% |

## Ten worst scenarios

### cs-008 (code-switch, difficulty 3, clean)
- reference: meeting ko postpone karte hain, next Monday shaam paune paanch baje
- hypothesis: मिटिंग को फोस्पोन करते हैं नेक्स्ट मुंदे साम पॉने पांच बाजे
- weekday expected `mon`, found nothing → `switch_point_slot_dropped`
- time expected `16:45`, found 04:45 → `am_pm_flip`

### otp-002 (otp-code, difficulty 1, clean)
- reference: OTP 482910 hai
- hypothesis: OTP 4,820,910 है.
- otp expected `482910`, found 4820910 → `digit_insertion`

### amt-002 (amount, difficulty 1, clean)
- reference: isme sirf pachas rupaye lagenge
- hypothesis: इसमें सिर्फ 25 रूपाय लगेंगे.
- amount expected `50`, found 25 → `amount_wrong_value`

### amt-005 (amount, difficulty 2, clean)
- reference: mujhe do lakh pachas hazaar ka loan chahiye
- hypothesis: मुझे दो लेख पाचस हजार का लोन चाहे.
- amount expected `250000`, found 50000 → `amount_wrong_value`

### amt-017 (amount, difficulty 3, clean)
- reference: ek lakh paintalis hazaar rupaye salary hai meri
- hypothesis: एक लेख 45,000 रुपाए सेलेरी है मेरी.
- amount expected `145000`, found 45000 → `amount_wrong_value`

### amt-020 (amount, difficulty 2, clean)
- reference: do sau pachas rupaye extra charge lagega
- hypothesis: दो सो पच्छस रूपाए एक्स्टर चार्ज लगेगा.
- amount expected `250`, found 25 → `amount_scale_error`

### amt-021 (amount, difficulty 3, clean)
- reference: ek crore pachas lakh ka project hai
- hypothesis: एक क्रोर पैचास लेख का प्रजेक्ट है,
- amount expected `15000000`, found 10000000 → `amount_wrong_value`

### amt-030 (amount, difficulty 3, clean)
- reference: payment pachpan hazaar aath sau pachas rupaye ki thi
- hypothesis: फेमेंट 55,825 रुपाये की थी.
- amount expected `55850`, found 55825 → `amount_wrong_value`

### cs-004 (code-switch, difficulty 2, clean)
- reference: appointment ko reschedule kar do to tomorrow, dopahar teen baje
- hypothesis: अपोइंटमेंट को रिसकेजूल कर दूटू टमॉरो दो पहर तीन बजे
- time expected `15:00`, found 03:00 → `am_pm_flip`

### cs-017 (code-switch, difficulty 3, clean)
- reference: mera name Rohan Verma hai, spelling R O H A N
- hypothesis: मेरनम रोहन वरम है, स्पेलिंग रो एचे एंग.
- name expected `Rohan Verma`, found rohan → `name_replaced`

## What broke

| pattern | count | share | meaning |
|---|---|---|---|
| `digit_drop` | 13 | 14.6% | One or more spoken digits or characters missing. |
| `double_triple_not_expanded` | 11 | 12.4% | 'double' / 'triple' digits lost or collapsed, so the digit string is too short. |
| `switch_point_slot_dropped` | 11 | 12.4% | Slot missing in a code-switch sentence, at or near the language switch. |
| `amount_missing` | 10 | 11.2% | No amount value found in the hypothesis at all. |
| `amount_wrong_value` | 7 | 7.9% | Amount present but a different value (not a pure scale or fraction slip). |
| `name_replaced` | 7 | 7.9% | A different known name was heard instead. |
| `name_dropped` | 6 | 6.7% | Name not found in the hypothesis. |
| `correction_ignored` | 5 | 5.6% | Self-correction not honoured: the hypothesis keeps the value the speaker retracted. |
| `am_pm_flip` | 3 | 3.4% | Right clock time, wrong half of the day. |
| `date_missing` | 3 | 3.4% | No date value found in the hypothesis at all. |
| `digit_insertion` | 3 | 3.4% | Extra digits or characters inserted. |
| `confirm_missing` | 2 | 2.2% | No confirm value found in the hypothesis at all. |
| `fraction_word_misread` | 2 | 2.2% | dedh / dhai / saadhe / sava / paune amount came out as a different value. |
| `time_half_hour_error` | 2 | 2.2% | saadhe / paune / sava / dedh / dhai time with the wrong minutes. |
| `amount_scale_error` | 1 | 1.1% | Right digits, wrong scale (e.g. 150 vs 1500, 2.5 lakh vs 25000). |
| `digit_sequence_wrong` | 1 | 1.1% | Digit string differs in a way that is not a plain drop, insertion or substitution. |
| `time_missing` | 1 | 1.1% | No time value found in the hypothesis at all. |
| `weekday_missing` | 1 | 1.1% | No weekday value found in the hypothesis at all. |

### digit_drop
- ph-001: expected `9876543210`, found nothing. heard: मेरा नमर 9-8-7-6-5-4-3-2-1 है
- ph-002: expected `9876501234`, found nothing. heard: 987,65,1234 पिक हॉल कर लीजिए
- ph-004: expected `9887265143`, found nothing. heard: मेरा नमबर 988725143 है.

### double_triple_not_expanded
- ph-003: expected `9877654321`, found nothing. heard: नम्ब है 9-8-7-6-5-3-2-1
- ph-005: expected `9994825763`, found nothing. heard: मेर वाट्साप नंबर ट्रिपल नाइन चार आठ दूपांच साथ छे तीन है
- ph-010: expected `7339862514`, found nothing. heard: मर नमबर साथ डबल ती नो आच्छे दो पांच एक चार है.

### switch_point_slot_dropped
- cs-001: expected `50`, found nothing. heard: फ्लीज मेरी मोबाइल रिचार्ज 50 रुपीज का कार दो.
- cs-002: expected `2000`, found nothing. heard: Refund कब तक फ्रोसेस होगा 2000 रुपीज का था?
- cs-005: expected `5000`, found nothing. heard: मुझे एक EMI holiday चाहिए, amount है 5000.

### amount_missing
- amt-001: expected `150`, found nothing. heard: मेरा बिल डेड़ सो रुपाये का है.
- amt-006: expected `3500`, found nothing. heard: फ्रीमियम साड़े 3,000 रुपाए साल का है.
- amt-014: expected `350000`, found nothing. heard: साड़े तीन लेख में गाड़ी निकल जाएगी

### amount_wrong_value
- amt-002: expected `50`, found 25. heard: इसमें सिर्फ 25 रूपाय लगेंगे.
- amt-005: expected `250000`, found 50000. heard: मुझे दो लेख पाचस हजार का लोन चाहे.
- amt-012: expected `250000`, found 2000000000. heard: 2,000,000,000 रुपाये का ट्रांस्फर करना है.

### name_replaced
- cs-017: expected `Rohan Verma`, found rohan. heard: मेरनम रोहन वरम है, स्पेलिंग रो एचे एंग.
- nm-001: expected `Rahul Sharma`, found rahul. heard: मेरा नाम राहुल सर्मा है.
- nm-003: expected `Suresh Iyer`, found suresh. heard: मैं सुरेश अयर बोल रहा हूँ

### name_dropped
- nm-002: expected `Priya Gupta`, found nothing. heard: मेरा नाम प्रियागुत्ता है.
- nm-004: expected `Mohammed Irfan`, found nothing. heard: بکنگ محمد عرفان کے نام پہ کار دو
- nm-008: expected `Flipkart`, found nothing. heard: मेन फ्लिप कार्ट से ओर्डर किया था

### correction_ignored
- sc-002: expected `7`, found 5. heard: ओर्डर पांच मतलब साथ आइटेम्स का है.
- sc-004: expected `04:00`, found 03:00, 04:00. heard: यूम, वो, डिलिवरी तीन बाजे, सौरी, चार बाजे खारवडू
- sc-009: expected `6`, found 5. heard: चार नहीं पांच नहीं नहीं सीचेची हानचे टिकट्स

### am_pm_flip
- td-020: expected `13:00`, found 01:00. heard: 20 October को दो पहर एक बजे
- cs-004: expected `15:00`, found 03:00. heard: अपोइंटमेंट को रिसकेजूल कर दूटू टमॉरो दो पहर तीन बजे
- cs-008: expected `16:45`, found 04:45. heard: मिटिंग को फोस्पोन करते हैं नेक्स्ट मुंदे साम पॉने पांच बाजे

### date_missing
- td-010: expected `15-08`, found nothing. heard: पंदर अंगस्त को ओफिस बैंड रहेगा
- td-012: expected `14-11`, found nothing. heard: दिवाली के बाद चदा नोवेंबर को फेमेंट डिव हैं।
- td-013: expected `25-12`, found nothing. heard: Booking to 15 with 11T2 की है.

### digit_insertion
- ph-007: expected `9812345678`, found nothing. heard: Plus 919800012345678 pay message bhajdu.
- otp-002: expected `482910`, found 4820910. heard: OTP 4,820,910 है.
- cs-003: expected `OD9912`, found IDOD9912. heard: मेरा order कल डिलिवर होना था बट अब ही तक नहीं AAYA, order IDOD9912 है.

### confirm_missing
- cf-001: expected `yes`, found nothing. heard: ہان بلکل ٹھیک ہے
- cf-006: expected `yes`, found nothing. heard: जीहान ये नमबर सही है

### fraction_word_misread
- amt-003: expected `250`, found 200. heard: मेरा बिल्द 200 रुपे का आया है.
- amt-019: expected `150000`, found 100000. heard: देर लाख रुपए की FD करवानी है.

### time_half_hour_error
- td-002: expected `05:30`, found 05:00. heard: सुबह सारे पांच बजे उठना है
- td-007: expected `23:30`, found 23:00. heard: रात के सारे ग्यारा बजे

### amount_scale_error
- amt-020: expected `250`, found 25. heard: दो सो पच्छस रूपाए एक्स्टर चार्ज लगेगा.

### digit_sequence_wrong
- ph-019: expected `7014253698`, found nothing. heard: Number Hair Plus 91, the 74 25th of October 2025 3698.

### time_missing
- td-004: expected `07:15`, found nothing. heard: सावसाथ बाजे की ट्रेन है

### weekday_missing
- td-014: expected `mon`, found nothing. heard: सोनवार को शाम चार बजे कोल कारना

## Tolerance audit

Spelling-tolerant mode maps a misspelt number-like word to a table word when it is a unique, close phonetic match (see README). Strict numbers above are untouched. Every slot whose reading changed is listed here.

### Rescued: not strict, strict under tolerance (12)

| id | condition | slot | expected | tolerant found | heard → table word | hypothesis |
|---|---|---|---|---|---|---|
| amt-001 | clean | amount | `150` | 150 | सो → sau | मेरा बिल डेड़ सो रुपाये का है. |
| amt-005 | clean | amount | `250000` | 250000 | लेख → lakh | मुझे दो लेख पाचस हजार का लोन चाहे. |
| amt-014 | clean | amount | `350000` | 350000 | लेख → lakh | साड़े तीन लेख में गाड़ी निकल जाएगी |
| amt-017 | clean | amount | `145000` | 145000 | लेख → lakh | एक लेख 45,000 रुपाए सेलेरी है मेरी. |
| amt-019 | clean | amount | `150000` | 150000 | देर → dedh | देर लाख रुपए की FD करवानी है. |
| amt-025 | clean | amount | `550` | 550 | सो → sau | साड़े पांच सो रुपाये में हो जाएगा |
| td-002 | clean | time | `05:30` | 05:30 | सारे → saadhe | सुबह सारे पांच बजे उठना है |
| td-007 | clean | time | `23:30` | 23:30 | सारे → saadhe | रात के सारे ग्यारा बजे |
| cs-016 | clean | amount | `500` | 500 | सो → sau | यार, can you transfer पांच सो रुपे अभी, अजिन्ट है? |
| cs-020 | clean | amount | `350` | 350 | सो → sau | Please काम करो मेरा डेटा पैक साड़े तीन सो रुपाये का एक्टिवे… |
| sc-003 | clean | amount | `300` | 300 | सो → sau | मेरे बिल दुसाव, नहीं, तीन सो रुपे का है. |
| sc-010 | clean | amount | `45000` | 45000 | फेंटेलेस → paintalis | मेरा अमाउंट पैचास हजार था, सॉरी, फेंटेलेस हजार. |

### Missing turned into a wrong value by tolerance (1)

| id | condition | slot | expected | tolerant found | heard → table word | hypothesis |
|---|---|---|---|---|---|---|
| amt-006 | clean | amount | `3500` | 16 | साल → solah | फ्रीमियम साड़े 3,000 रुपाए साल का है. |

### Strict before, not strict under tolerance (0)

None.
